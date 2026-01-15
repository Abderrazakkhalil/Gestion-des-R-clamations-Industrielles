"""
Model Registry - Manages model versions with hot-swap capability.
Enables zero-downtime deployment with version tracking and rollback.
"""

import json
import logging
import shutil
import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)


class ModelStatus(str, Enum):
    """Status of a model version."""
    TRAINING = "training"
    VALIDATING = "validating"
    READY = "ready"
    ACTIVE = "active"
    RETIRED = "retired"
    FAILED = "failed"


@dataclass
class ModelVersion:
    """A registered model version."""
    version_id: str
    version_number: str
    model_path: str
    created_at: str
    status: str
    metrics: Optional[Dict] = None
    parent_version: Optional[str] = None
    training_batch_id: Optional[str] = None
    description: Optional[str] = None
    is_active: bool = False
    
    def to_dict(self) -> dict:
        result = asdict(self)
        if isinstance(result.get("metrics"), str):
            result["metrics"] = json.loads(result["metrics"])
        return result


class ModelRegistry:
    """
    Registry for managing model versions.
    
    Features:
    - Version tracking with metadata
    - Hot-swap between versions
    - Automatic rollback on degradation
    - Audit trail of all changes
    """
    
    _instance = None
    _lock = threading.Lock()
    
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
        self._db_path = Path(__file__).parent.parent.parent.parent / "data" / "model_registry.db"
        self._models_path = Path(__file__).parent.parent.parent.parent.parent / "models"
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._models_path.mkdir(parents=True, exist_ok=True)
        
        self._active_version: Optional[str] = None
        self._swap_callbacks: List[callable] = []
        self._swap_lock = threading.RLock()
        
        self._init_database()
        self._load_active_version()
        
        logger.info(f"ModelRegistry initialized. Active version: {self._active_version}")
    
    def _init_database(self):
        """Initialize the model registry database."""
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            
            # Model versions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS model_versions (
                    version_id TEXT PRIMARY KEY,
                    version_number TEXT NOT NULL,
                    model_path TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    status TEXT DEFAULT 'training',
                    metrics TEXT,
                    parent_version TEXT,
                    training_batch_id TEXT,
                    description TEXT,
                    is_active INTEGER DEFAULT 0
                )
            """)
            
            # Version swap history
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS swap_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    from_version TEXT,
                    to_version TEXT NOT NULL,
                    swap_type TEXT NOT NULL,
                    swapped_at TEXT NOT NULL,
                    swapped_by TEXT,
                    reason TEXT,
                    rollback_from TEXT
                )
            """)
            
            # Performance monitoring
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS version_performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    version_id TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    inference_count INTEGER DEFAULT 0,
                    avg_latency_ms REAL,
                    error_count INTEGER DEFAULT 0,
                    accuracy_sample REAL,
                    FOREIGN KEY(version_id) REFERENCES model_versions(version_id)
                )
            """)
            
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_version_status ON model_versions(status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_version_active ON model_versions(is_active)")
            
            conn.commit()
    
    def _load_active_version(self):
        """Load the currently active model version."""
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT version_id FROM model_versions WHERE is_active = 1"
            )
            row = cursor.fetchone()
            if row:
                self._active_version = row[0]
    
    def register_version(
        self,
        version_number: str,
        model_path: str,
        parent_version: Optional[str] = None,
        training_batch_id: Optional[str] = None,
        description: Optional[str] = None
    ) -> str:
        """
        Register a new model version.
        
        Returns:
            The version ID of the registered model.
        """
        version_id = f"v{version_number}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO model_versions 
                (version_id, version_number, model_path, created_at, status,
                 parent_version, training_batch_id, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                version_id,
                version_number,
                model_path,
                datetime.utcnow().isoformat(),
                ModelStatus.TRAINING,
                parent_version,
                training_batch_id,
                description
            ))
            
            conn.commit()
        
        logger.info(f"Registered new model version: {version_id}")
        return version_id
    
    def update_status(
        self,
        version_id: str,
        status: ModelStatus,
        metrics: Optional[Dict] = None
    ):
        """Update the status and optionally metrics of a model version."""
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            
            if metrics:
                cursor.execute("""
                    UPDATE model_versions 
                    SET status = ?, metrics = ?
                    WHERE version_id = ?
                """, (status, json.dumps(metrics), version_id))
            else:
                cursor.execute("""
                    UPDATE model_versions 
                    SET status = ?
                    WHERE version_id = ?
                """, (status, version_id))
            
            conn.commit()
        
        logger.info(f"Updated version {version_id} status to {status}")
    
    def hot_swap(
        self,
        to_version: str,
        swapped_by: str = "system",
        reason: str = None,
        is_rollback: bool = False
    ) -> Tuple[bool, str]:
        """
        Perform hot-swap to a new model version.
        
        This is thread-safe and supports zero-downtime deployment.
        
        Returns:
            Tuple of (success, message)
        """
        with self._swap_lock:
            # Verify target version exists and is ready
            target = self.get_version(to_version)
            if not target:
                return False, f"Version {to_version} not found"
            
            if target["status"] not in [ModelStatus.READY, ModelStatus.ACTIVE]:
                return False, f"Version {to_version} is not ready for deployment (status: {target['status']})"
            
            from_version = self._active_version
            
            try:
                with sqlite3.connect(self._db_path) as conn:
                    cursor = conn.cursor()
                    
                    # Deactivate current version
                    if from_version:
                        cursor.execute("""
                            UPDATE model_versions 
                            SET is_active = 0, status = ?
                            WHERE version_id = ?
                        """, (ModelStatus.READY, from_version))
                    
                    # Activate new version
                    cursor.execute("""
                        UPDATE model_versions 
                        SET is_active = 1, status = ?
                        WHERE version_id = ?
                    """, (ModelStatus.ACTIVE, to_version))
                    
                    # Log swap event
                    cursor.execute("""
                        INSERT INTO swap_history 
                        (from_version, to_version, swap_type, swapped_at, swapped_by, reason, rollback_from)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        from_version,
                        to_version,
                        "rollback" if is_rollback else "upgrade",
                        datetime.utcnow().isoformat(),
                        swapped_by,
                        reason,
                        from_version if is_rollback else None
                    ))
                    
                    conn.commit()
                
                self._active_version = to_version
                
                # Notify callbacks
                for callback in self._swap_callbacks:
                    try:
                        callback(from_version, to_version)
                    except Exception as e:
                        logger.error(f"Swap callback failed: {e}")
                
                logger.info(f"Hot-swap completed: {from_version} -> {to_version}")
                return True, f"Successfully swapped from {from_version} to {to_version}"
                
            except Exception as e:
                logger.exception(f"Hot-swap failed: {e}")
                return False, f"Hot-swap failed: {str(e)}"
    
    def rollback(self, swapped_by: str = "system", reason: str = "Performance degradation") -> Tuple[bool, str]:
        """
        Rollback to the previous model version.
        
        Returns:
            Tuple of (success, message)
        """
        # Find previous version
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT to_version FROM swap_history 
                WHERE swap_type = 'upgrade'
                ORDER BY swapped_at DESC 
                LIMIT 1 OFFSET 1
            """)
            row = cursor.fetchone()
            
            if not row:
                # Try to find any ready version
                cursor.execute("""
                    SELECT version_id FROM model_versions 
                    WHERE status = ? AND version_id != ?
                    ORDER BY created_at DESC
                    LIMIT 1
                """, (ModelStatus.READY, self._active_version))
                row = cursor.fetchone()
            
            if not row:
                return False, "No previous version available for rollback"
            
            previous_version = row[0]
        
        return self.hot_swap(
            previous_version,
            swapped_by=swapped_by,
            reason=reason,
            is_rollback=True
        )
    
    def get_version(self, version_id: str) -> Optional[Dict]:
        """Get a specific model version."""
        with sqlite3.connect(self._db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM model_versions WHERE version_id = ?",
                (version_id,)
            )
            row = cursor.fetchone()
            if row:
                result = dict(row)
                metrics = {}
                if result.get("metrics"):
                    metrics = json.loads(result["metrics"])
                    result["metrics"] = metrics
                result["is_active"] = bool(result["is_active"])
                # Add flattened metrics for frontend compatibility
                result["accuracy"] = metrics.get("accuracy")
                result["f1_score"] = metrics.get("f1_score") or metrics.get("f1")
                result["training_samples"] = metrics.get("training_samples", 0)
                result["notes"] = result.get("description")
                return result
            return None
    
    def get_active_version(self) -> Optional[Dict]:
        """Get the currently active model version."""
        if self._active_version:
            return self.get_version(self._active_version)
        return None
    
    def get_active_model_path(self) -> Optional[Path]:
        """Get the path to the currently active model."""
        active = self.get_active_version()
        if active:
            return Path(active["model_path"])
        return None
    
    def list_versions(
        self,
        status: Optional[ModelStatus] = None,
        limit: int = 50
    ) -> List[Dict]:
        """List model versions with optional status filter."""
        with sqlite3.connect(self._db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            if status:
                cursor.execute("""
                    SELECT * FROM model_versions 
                    WHERE status = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (status, limit))
            else:
                cursor.execute("""
                    SELECT * FROM model_versions 
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (limit,))
            
            results = []
            for row in cursor.fetchall():
                result = dict(row)
                metrics = {}
                if result.get("metrics"):
                    metrics = json.loads(result["metrics"])
                    result["metrics"] = metrics
                result["is_active"] = bool(result["is_active"])
                # Add flattened metrics for frontend compatibility
                result["accuracy"] = metrics.get("accuracy")
                result["f1_score"] = metrics.get("f1_score") or metrics.get("f1")
                result["training_samples"] = metrics.get("training_samples", 0)
                result["notes"] = result.get("description")
                results.append(result)
            
            return results
    
    def get_swap_history(self, limit: int = 50) -> List[Dict]:
        """Get the history of model swaps."""
        with sqlite3.connect(self._db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM swap_history 
                ORDER BY swapped_at DESC
                LIMIT ?
            """, (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def record_performance(
        self,
        version_id: str,
        inference_count: int,
        avg_latency_ms: float,
        error_count: int = 0,
        accuracy_sample: float = None
    ):
        """Record performance metrics for a model version."""
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO version_performance 
                (version_id, recorded_at, inference_count, avg_latency_ms, error_count, accuracy_sample)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                version_id,
                datetime.utcnow().isoformat(),
                inference_count,
                avg_latency_ms,
                error_count,
                accuracy_sample
            ))
            conn.commit()
    
    def should_rollback(self, version_id: str, threshold_error_rate: float = 0.1) -> bool:
        """
        Check if a version should be rolled back based on performance.
        
        Returns True if error rate exceeds threshold.
        """
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT SUM(inference_count), SUM(error_count)
                FROM version_performance
                WHERE version_id = ?
                AND recorded_at > datetime('now', '-1 hour')
            """, (version_id,))
            
            row = cursor.fetchone()
            if row and row[0] and row[0] > 0:
                error_rate = row[1] / row[0]
                return error_rate > threshold_error_rate
            
            return False
    
    def register_swap_callback(self, callback: callable):
        """Register a callback to be called on hot-swap."""
        self._swap_callbacks.append(callback)
    
    def get_next_version_number(self) -> str:
        """Get the next available version number."""
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT version_number FROM model_versions 
                ORDER BY created_at DESC 
                LIMIT 1
            """)
            row = cursor.fetchone()
            
            if row:
                try:
                    current = int(row[0].replace("v", "").split(".")[0])
                    return f"{current + 1}.0"
                except:
                    pass
            
            return "1.0"


# Singleton accessor
_model_registry: Optional[ModelRegistry] = None

def get_model_registry() -> ModelRegistry:
    """Get the singleton ModelRegistry instance."""
    global _model_registry
    if _model_registry is None:
        _model_registry = ModelRegistry()
    return _model_registry
