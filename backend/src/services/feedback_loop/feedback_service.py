"""
Feedback Service - Captures and manages operator corrections.
Handles feedback dataset, validation, and trigger mechanism.
"""

import json
import logging
import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)


class FeedbackStatus(str, Enum):
    """Status of a feedback entry."""
    PENDING = "pending"  # Not yet used for training
    QUEUED = "queued"    # Queued for next training batch
    USED = "used"        # Used in training
    INVALID = "invalid"  # Marked as invalid/noisy


@dataclass
class FeedbackEntry:
    """A single feedback correction from an operator."""
    id: str
    complaint_id: str
    original_text: str
    predicted_label: str
    corrected_label: str
    operator_id: str
    operator_name: str
    timestamp: str
    model_version: str
    confidence_score: float
    status: str = FeedbackStatus.PENDING
    notes: Optional[str] = None
    
    def to_dict(self) -> dict:
        return asdict(self)


class FeedbackService:
    """
    Service for managing operator feedback and corrections.
    
    Features:
    - Store and retrieve feedback entries
    - Validation and deduplication
    - Trigger mechanism for retraining
    - Audit history
    """
    
    _instance = None
    _lock = threading.Lock()
    
    # Configurable thresholds
    DEFAULT_TRIGGER_THRESHOLD = 50  # Minimum feedback entries to trigger retraining
    MIN_QUALITY_THRESHOLD = 0.8     # Minimum quality score for feedback
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self._initialized = True
        self._db_path = Path(__file__).parent.parent.parent.parent / "data" / "feedback.db"
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._trigger_threshold = self.DEFAULT_TRIGGER_THRESHOLD
        self._trigger_callbacks: List[callable] = []
        
        self._init_database()
        logger.info(f"FeedbackService initialized with DB at {self._db_path}")
    
    def _init_database(self):
        """Initialize the feedback database schema."""
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            
            # Feedback entries table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS feedback_entries (
                    id TEXT PRIMARY KEY,
                    complaint_id TEXT NOT NULL,
                    original_text TEXT NOT NULL,
                    predicted_label TEXT NOT NULL,
                    corrected_label TEXT NOT NULL,
                    operator_id TEXT NOT NULL,
                    operator_name TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    model_version TEXT NOT NULL,
                    confidence_score REAL DEFAULT 0.0,
                    status TEXT DEFAULT 'pending',
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(complaint_id, corrected_label)
                )
            """)
            
            # Trigger events table (audit log)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trigger_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    feedback_count INTEGER NOT NULL,
                    threshold INTEGER NOT NULL,
                    triggered_at TEXT NOT NULL,
                    model_version_from TEXT,
                    model_version_to TEXT,
                    status TEXT DEFAULT 'triggered',
                    details TEXT
                )
            """)
            
            # Training batches table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS training_batches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_id TEXT UNIQUE NOT NULL,
                    feedback_ids TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    model_version TEXT,
                    training_started_at TEXT,
                    training_completed_at TEXT,
                    metrics TEXT
                )
            """)
            
            # Create indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_feedback_status ON feedback_entries(status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_feedback_complaint ON feedback_entries(complaint_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_feedback_timestamp ON feedback_entries(timestamp)")
            
            conn.commit()
    
    def add_feedback(self, feedback: FeedbackEntry) -> Tuple[bool, str]:
        """
        Add a new feedback entry.
        
        Returns:
            Tuple of (success, message)
        """
        # Validate feedback
        is_valid, validation_msg = self._validate_feedback(feedback)
        if not is_valid:
            return False, validation_msg
        
        try:
            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO feedback_entries 
                    (id, complaint_id, original_text, predicted_label, corrected_label,
                     operator_id, operator_name, timestamp, model_version, 
                     confidence_score, status, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    feedback.id,
                    feedback.complaint_id,
                    feedback.original_text,
                    feedback.predicted_label,
                    feedback.corrected_label,
                    feedback.operator_id,
                    feedback.operator_name,
                    feedback.timestamp,
                    feedback.model_version,
                    feedback.confidence_score,
                    feedback.status,
                    feedback.notes
                ))
                
                conn.commit()
            
            logger.info(f"Feedback added: {feedback.id} for complaint {feedback.complaint_id}")
            
            # Check if trigger threshold reached
            self._check_trigger()
            
            return True, "Feedback recorded successfully"
            
        except sqlite3.IntegrityError:
            return False, "Duplicate feedback: This correction already exists"
        except Exception as e:
            logger.exception(f"Failed to add feedback: {e}")
            return False, f"Failed to add feedback: {str(e)}"
    
    def _validate_feedback(self, feedback: FeedbackEntry) -> Tuple[bool, str]:
        """Validate feedback entry for quality and consistency."""
        
        # Check required fields
        if not feedback.complaint_id:
            return False, "Complaint ID is required"
        if not feedback.original_text or len(feedback.original_text.strip()) < 10:
            return False, "Original text must be at least 10 characters"
        if not feedback.corrected_label:
            return False, "Corrected label is required"
        if feedback.predicted_label == feedback.corrected_label:
            return False, "Corrected label must be different from predicted label"
        
        # Validate label is in allowed list
        valid_labels = [
            "Maintenance", "Qualité", "IT", "Logistique", 
            "SAV", "HSE", "Classification"
        ]
        if feedback.corrected_label not in valid_labels:
            return False, f"Invalid label. Must be one of: {valid_labels}"
        
        return True, "Valid"
    
    def _check_trigger(self):
        """Check if trigger threshold is reached and fire callbacks."""
        pending_count = self.get_pending_count()
        
        if pending_count >= self._trigger_threshold:
            logger.info(f"Trigger threshold reached: {pending_count} >= {self._trigger_threshold}")
            
            # Log trigger event
            self._log_trigger_event("threshold_reached", pending_count)
            
            # Fire callbacks
            for callback in self._trigger_callbacks:
                try:
                    callback(pending_count)
                except Exception as e:
                    logger.exception(f"Trigger callback failed: {e}")
    
    def _log_trigger_event(self, event_type: str, feedback_count: int, details: dict = None):
        """Log a trigger event for auditing."""
        try:
            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO trigger_events 
                    (event_type, feedback_count, threshold, triggered_at, details)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    event_type,
                    feedback_count,
                    self._trigger_threshold,
                    datetime.utcnow().isoformat(),
                    json.dumps(details) if details else None
                ))
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to log trigger event: {e}")
    
    def get_pending_count(self) -> int:
        """Get count of pending feedback entries."""
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM feedback_entries WHERE status = ?",
                (FeedbackStatus.PENDING,)
            )
            return cursor.fetchone()[0]
    
    def get_pending_feedback(self, limit: int = 1000) -> List[Dict]:
        """Get all pending feedback entries."""
        with sqlite3.connect(self._db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM feedback_entries 
                WHERE status = ?
                ORDER BY timestamp ASC
                LIMIT ?
            """, (FeedbackStatus.PENDING, limit))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_feedback_by_id(self, feedback_id: str) -> Optional[Dict]:
        """Get a specific feedback entry by ID."""
        with sqlite3.connect(self._db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM feedback_entries WHERE id = ?",
                (feedback_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_feedback_for_complaint(self, complaint_id: str) -> List[Dict]:
        """Get all feedback entries for a specific complaint."""
        with sqlite3.connect(self._db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM feedback_entries WHERE complaint_id = ? ORDER BY timestamp DESC",
                (complaint_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
    
    def mark_as_queued(self, feedback_ids: List[str], batch_id: str) -> int:
        """Mark feedback entries as queued for training."""
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            
            placeholders = ",".join("?" * len(feedback_ids))
            cursor.execute(f"""
                UPDATE feedback_entries 
                SET status = ?
                WHERE id IN ({placeholders})
            """, [FeedbackStatus.QUEUED] + feedback_ids)
            
            # Create training batch record
            cursor.execute("""
                INSERT INTO training_batches (batch_id, feedback_ids, created_at)
                VALUES (?, ?, ?)
            """, (batch_id, json.dumps(feedback_ids), datetime.utcnow().isoformat()))
            
            conn.commit()
            return cursor.rowcount
    
    def mark_as_used(self, batch_id: str, model_version: str, metrics: dict = None):
        """Mark a training batch as used after successful training."""
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            
            # Get feedback IDs from batch
            cursor.execute(
                "SELECT feedback_ids FROM training_batches WHERE batch_id = ?",
                (batch_id,)
            )
            row = cursor.fetchone()
            if row:
                feedback_ids = json.loads(row[0])
                placeholders = ",".join("?" * len(feedback_ids))
                
                # Update feedback entries
                cursor.execute(f"""
                    UPDATE feedback_entries 
                    SET status = ?
                    WHERE id IN ({placeholders})
                """, [FeedbackStatus.USED] + feedback_ids)
                
                # Update batch record
                cursor.execute("""
                    UPDATE training_batches 
                    SET status = 'completed', 
                        model_version = ?,
                        training_completed_at = ?,
                        metrics = ?
                    WHERE batch_id = ?
                """, (
                    model_version,
                    datetime.utcnow().isoformat(),
                    json.dumps(metrics) if metrics else None,
                    batch_id
                ))
            
            conn.commit()
    
    def get_statistics(self) -> Dict:
        """Get feedback statistics."""
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            
            # Count by status
            cursor.execute("""
                SELECT status, COUNT(*) FROM feedback_entries GROUP BY status
            """)
            status_counts = dict(cursor.fetchall())
            
            # Count by corrected label
            cursor.execute("""
                SELECT corrected_label, COUNT(*) 
                FROM feedback_entries 
                GROUP BY corrected_label
                ORDER BY COUNT(*) DESC
            """)
            label_distribution = dict(cursor.fetchall())
            
            # Get last training date from trigger events
            cursor.execute("""
                SELECT triggered_at FROM trigger_events 
                WHERE event_type = 'training_completed'
                ORDER BY triggered_at DESC 
                LIMIT 1
            """)
            row = cursor.fetchone()
            last_training_date = row[0] if row else None
            
            # Training batches
            cursor.execute("""
                SELECT status, COUNT(*) FROM training_batches GROUP BY status
            """)
            batch_counts = dict(cursor.fetchall())
            
            pending_count = status_counts.get(FeedbackStatus.PENDING, 0)
            
            return {
                # Fields expected by frontend
                "total_corrections": sum(status_counts.values()),
                "corrections_since_last_training": pending_count,
                "training_threshold": self._trigger_threshold,
                "training_recommended": pending_count >= self._trigger_threshold,
                "last_training_date": last_training_date,
                # Additional detailed fields
                "pending_count": pending_count,
                "queued_count": status_counts.get(FeedbackStatus.QUEUED, 0),
                "used_count": status_counts.get(FeedbackStatus.USED, 0),
                "invalid_count": status_counts.get(FeedbackStatus.INVALID, 0),
                "status_breakdown": status_counts,
                "label_distribution": label_distribution,
                "training_batches": batch_counts,
                "ready_for_training": pending_count >= self._trigger_threshold
            }
    
    def set_trigger_threshold(self, threshold: int):
        """Set the trigger threshold for retraining."""
        if threshold < 10:
            raise ValueError("Threshold must be at least 10")
        self._trigger_threshold = threshold
        logger.info(f"Trigger threshold set to {threshold}")
    
    def register_trigger_callback(self, callback: callable):
        """Register a callback to be called when trigger threshold is reached."""
        self._trigger_callbacks.append(callback)
    
    def export_training_data(self, include_used: bool = False) -> List[Dict]:
        """
        Export feedback data for training.
        
        Returns list of {text, label} pairs suitable for model training.
        """
        status_filter = [FeedbackStatus.PENDING, FeedbackStatus.QUEUED]
        if include_used:
            status_filter.append(FeedbackStatus.USED)
        
        placeholders = ",".join("?" * len(status_filter))
        
        with sqlite3.connect(self._db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(f"""
                SELECT original_text, corrected_label 
                FROM feedback_entries 
                WHERE status IN ({placeholders})
            """, status_filter)
            
            return [
                {"text": row["original_text"], "label": row["corrected_label"]}
                for row in cursor.fetchall()
            ]

    def get_recent_feedback(self, limit: int = 10) -> List[Dict]:
        """
        Get the most recent feedback entries (all statuses).
        
        Returns list of feedback entries ordered by timestamp descending.
        """
        with sqlite3.connect(self._db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, complaint_id, original_text, predicted_label, 
                       corrected_label, operator_id, operator_name, 
                       timestamp as created_at, status, notes
                FROM feedback_entries 
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))
            
            return [dict(row) for row in cursor.fetchall()]


# Singleton accessor
_feedback_service: Optional[FeedbackService] = None

def get_feedback_service() -> FeedbackService:
    """Get the singleton FeedbackService instance."""
    global _feedback_service
    if _feedback_service is None:
        _feedback_service = FeedbackService()
    return _feedback_service
