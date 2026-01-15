"""
Visual Dataset Database Module
Manages visual object mappings, annotations, datasets, and YOLO training data.
Strictly separated from document/OCR data - only for visual proof images.
"""

import json
import sqlite3
import uuid
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel

logger = logging.getLogger(__name__)


# ============================================================
# ENUMS & MODELS
# ============================================================

class AnnotationStatus(str, Enum):
    """Status of an annotation."""
    UNVERIFIED = "unverified"          # User submitted, awaiting review
    APPROVED = "approved"              # Admin approved - ready for training
    CORRECTED = "corrected"            # Admin corrected the annotation
    REJECTED = "rejected"              # Admin rejected - won't be used


class DatasetStatus(str, Enum):
    """Status of a dataset."""
    DRAFT = "draft"                    # Being built
    READY = "ready"                    # Ready for training
    TRAINING = "training"              # Currently training
    TRAINED = "trained"                # Training completed


class TrainingStatus(str, Enum):
    """Status of a training job."""
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class MaturityLevel(int, Enum):
    """AI-assisted annotation maturity levels."""
    MANUAL = 0                         # User draws all boxes
    AI_ASSISTED = 1                    # AI proposes, user confirms
    SEMI_AUTOMATIC = 2                 # AI predicts, user only confirms


# ============================================================
# DATABASE SETUP
# ============================================================

# Database path
VISUAL_DB_PATH = Path(__file__).parent.parent.parent / "data" / "visual_datasets.db"
VISUAL_DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_visual_db_connection():
    """Get SQLite connection for visual dataset database."""
    conn = sqlite3.connect(str(VISUAL_DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_visual_database():
    """Initialize all visual dataset tables."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    # --------------------------------------------------------
    # 1. VISUAL OBJECT CLASSES (Admin-configurable)
    # --------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS visual_object_classes (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            display_name TEXT NOT NULL,
            description TEXT,
            color TEXT DEFAULT '#3B82F6',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            is_active INTEGER DEFAULT 1
        )
    """)
    
    # --------------------------------------------------------
    # 2. COMPLAINT TYPE TO VISUAL OBJECT MAPPING
    # --------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaint_visual_mapping (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_type TEXT NOT NULL,
            visual_object_class_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (visual_object_class_id) REFERENCES visual_object_classes(id),
            UNIQUE(complaint_type, visual_object_class_id)
        )
    """)
    
    # --------------------------------------------------------
    # 3. ANNOTATED IMAGES
    # --------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS annotated_images (
            id TEXT PRIMARY KEY,
            claim_id TEXT,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            image_path TEXT NOT NULL,
            image_width INTEGER NOT NULL,
            image_height INTEGER NOT NULL,
            complaint_type TEXT,
            submitted_by TEXT NOT NULL,
            submitted_at TEXT NOT NULL,
            status TEXT DEFAULT 'unverified',
            reviewed_by TEXT,
            reviewed_at TEXT,
            review_notes TEXT,
            maturity_level INTEGER DEFAULT 0,
            ai_model_used TEXT,
            tenant_id TEXT DEFAULT 'default',
            project_id TEXT DEFAULT 'default'
        )
    """)
    
    # --------------------------------------------------------
    # 4. BOUNDING BOX ANNOTATIONS
    # --------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bounding_boxes (
            id TEXT PRIMARY KEY,
            image_id TEXT NOT NULL,
            visual_object_class_id TEXT NOT NULL,
            x_center REAL NOT NULL,
            y_center REAL NOT NULL,
            width REAL NOT NULL,
            height REAL NOT NULL,
            confidence REAL,
            is_ai_generated INTEGER DEFAULT 0,
            is_user_corrected INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (image_id) REFERENCES annotated_images(id) ON DELETE CASCADE,
            FOREIGN KEY (visual_object_class_id) REFERENCES visual_object_classes(id)
        )
    """)
    
    # --------------------------------------------------------
    # 5. DATASETS (YOLO-ready, versioned)
    # --------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS datasets (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            version TEXT NOT NULL,
            description TEXT,
            tenant_id TEXT DEFAULT 'default',
            project_id TEXT DEFAULT 'default',
            status TEXT DEFAULT 'draft',
            image_count INTEGER DEFAULT 0,
            class_count INTEGER DEFAULT 0,
            classes_json TEXT,
            data_yaml_path TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            created_by TEXT,
            min_samples_threshold INTEGER DEFAULT 50,
            UNIQUE(tenant_id, project_id, name, version)
        )
    """)
    
    # --------------------------------------------------------
    # 6. DATASET IMAGES (link table)
    # --------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dataset_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dataset_id TEXT NOT NULL,
            image_id TEXT NOT NULL,
            split TEXT DEFAULT 'train',
            added_at TEXT NOT NULL,
            FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE,
            FOREIGN KEY (image_id) REFERENCES annotated_images(id),
            UNIQUE(dataset_id, image_id)
        )
    """)
    
    # --------------------------------------------------------
    # 7. TRAINED MODELS (versioned, linked to datasets)
    # --------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trained_models (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            version TEXT NOT NULL,
            dataset_id TEXT NOT NULL,
            dataset_version TEXT NOT NULL,
            model_type TEXT DEFAULT 'yolov8n',
            model_path TEXT,
            weights_path TEXT,
            epochs INTEGER,
            batch_size INTEGER,
            image_size INTEGER DEFAULT 640,
            status TEXT DEFAULT 'queued',
            metrics_json TEXT,
            training_log TEXT,
            started_at TEXT,
            completed_at TEXT,
            created_at TEXT NOT NULL,
            created_by TEXT,
            is_active INTEGER DEFAULT 0,
            FOREIGN KEY (dataset_id) REFERENCES datasets(id)
        )
    """)
    
    # --------------------------------------------------------
    # 8. TRAINING JOBS (async queue)
    # --------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS training_jobs (
            id TEXT PRIMARY KEY,
            model_id TEXT NOT NULL,
            dataset_id TEXT NOT NULL,
            status TEXT DEFAULT 'queued',
            progress REAL DEFAULT 0,
            current_epoch INTEGER DEFAULT 0,
            total_epochs INTEGER,
            error_message TEXT,
            worker_id TEXT,
            queued_at TEXT NOT NULL,
            started_at TEXT,
            completed_at TEXT,
            FOREIGN KEY (model_id) REFERENCES trained_models(id),
            FOREIGN KEY (dataset_id) REFERENCES datasets(id)
        )
    """)
    
    # --------------------------------------------------------
    # 9. EXTERNAL DATASET IMPORTS
    # --------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dataset_imports (
            id TEXT PRIMARY KEY,
            source_format TEXT NOT NULL,
            source_path TEXT NOT NULL,
            target_dataset_id TEXT,
            class_mapping_json TEXT,
            status TEXT DEFAULT 'pending',
            imported_images INTEGER DEFAULT 0,
            imported_annotations INTEGER DEFAULT 0,
            errors_json TEXT,
            imported_at TEXT,
            imported_by TEXT
        )
    """)
    
    # --------------------------------------------------------
    # 10. AUGMENTATION CONFIGS
    # --------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS augmentation_configs (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            config_json TEXT NOT NULL,
            is_default INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    
    conn.commit()
    conn.close()
    logger.info(f"Visual dataset database initialized at: {VISUAL_DB_PATH}")


# Initialize on module load
init_visual_database()


# ============================================================
# VISUAL OBJECT CLASS OPERATIONS
# ============================================================

def create_visual_object_class(
    name: str,
    display_name: str,
    description: str = None,
    color: str = "#3B82F6"
) -> dict:
    """Create a new visual object class."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    class_id = f"voc-{uuid.uuid4().hex[:8]}"
    now = datetime.utcnow().isoformat()
    
    cursor.execute("""
        INSERT INTO visual_object_classes 
        (id, name, display_name, description, color, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (class_id, name, display_name, description, color, now, now))
    
    conn.commit()
    conn.close()
    
    return get_visual_object_class(class_id)


def get_visual_object_class(class_id: str) -> Optional[dict]:
    """Get a visual object class by ID."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM visual_object_classes WHERE id = ?", (class_id,))
    row = cursor.fetchone()
    conn.close()
    
    return dict(row) if row else None


def get_all_visual_object_classes(active_only: bool = True) -> List[dict]:
    """Get all visual object classes."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    if active_only:
        cursor.execute("SELECT * FROM visual_object_classes WHERE is_active = 1 ORDER BY name")
    else:
        cursor.execute("SELECT * FROM visual_object_classes ORDER BY name")
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def update_visual_object_class(class_id: str, **kwargs) -> Optional[dict]:
    """Update a visual object class."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    allowed_fields = ['name', 'display_name', 'description', 'color', 'is_active']
    updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
    
    if not updates:
        conn.close()
        return get_visual_object_class(class_id)
    
    updates['updated_at'] = datetime.utcnow().isoformat()
    
    set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
    values = list(updates.values()) + [class_id]
    
    cursor.execute(f"UPDATE visual_object_classes SET {set_clause} WHERE id = ?", values)
    conn.commit()
    conn.close()
    
    return get_visual_object_class(class_id)


def delete_visual_object_class(class_id: str) -> bool:
    """Soft delete a visual object class."""
    return update_visual_object_class(class_id, is_active=0) is not None


# ============================================================
# COMPLAINT TYPE MAPPING OPERATIONS
# ============================================================

def add_complaint_visual_mapping(complaint_type: str, visual_object_class_id: str) -> bool:
    """Add a mapping between complaint type and visual object class."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT OR IGNORE INTO complaint_visual_mapping 
            (complaint_type, visual_object_class_id, created_at)
            VALUES (?, ?, ?)
        """, (complaint_type, visual_object_class_id, datetime.utcnow().isoformat()))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error adding mapping: {e}")
        conn.close()
        return False


def remove_complaint_visual_mapping(complaint_type: str, visual_object_class_id: str) -> bool:
    """Remove a mapping between complaint type and visual object class."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        DELETE FROM complaint_visual_mapping 
        WHERE complaint_type = ? AND visual_object_class_id = ?
    """, (complaint_type, visual_object_class_id))
    
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return deleted


def get_visual_objects_for_complaint(complaint_type: str) -> List[dict]:
    """Get all visual object classes allowed for a complaint type."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT voc.* FROM visual_object_classes voc
        JOIN complaint_visual_mapping cvm ON voc.id = cvm.visual_object_class_id
        WHERE cvm.complaint_type = ? AND voc.is_active = 1
        ORDER BY voc.name
    """, (complaint_type,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def get_all_complaint_mappings() -> Dict[str, List[dict]]:
    """Get all complaint type to visual object mappings."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT cvm.complaint_type, voc.* 
        FROM complaint_visual_mapping cvm
        JOIN visual_object_classes voc ON cvm.visual_object_class_id = voc.id
        WHERE voc.is_active = 1
        ORDER BY cvm.complaint_type, voc.name
    """)
    
    rows = cursor.fetchall()
    conn.close()
    
    mappings = {}
    for row in rows:
        complaint_type = row['complaint_type']
        if complaint_type not in mappings:
            mappings[complaint_type] = []
        mappings[complaint_type].append({
            'id': row['id'],
            'name': row['name'],
            'display_name': row['display_name'],
            'color': row['color']
        })
    
    return mappings


def set_complaint_visual_mappings(complaint_type: str, visual_object_class_ids: List[str]) -> bool:
    """Set all mappings for a complaint type (replaces existing)."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    try:
        # Remove existing mappings
        cursor.execute(
            "DELETE FROM complaint_visual_mapping WHERE complaint_type = ?",
            (complaint_type,)
        )
        
        # Add new mappings
        now = datetime.utcnow().isoformat()
        for class_id in visual_object_class_ids:
            cursor.execute("""
                INSERT INTO complaint_visual_mapping 
                (complaint_type, visual_object_class_id, created_at)
                VALUES (?, ?, ?)
            """, (complaint_type, class_id, now))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error setting mappings: {e}")
        conn.rollback()
        conn.close()
        return False


# ============================================================
# ANNOTATED IMAGE OPERATIONS
# ============================================================

def create_annotated_image(
    original_filename: str,
    stored_filename: str,
    image_path: str,
    image_width: int,
    image_height: int,
    submitted_by: str,
    claim_id: str = None,
    complaint_type: str = None,
    tenant_id: str = "default",
    project_id: str = "default",
    maturity_level: int = 0,
    ai_model_used: str = None
) -> dict:
    """Create a new annotated image record."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    image_id = f"img-{uuid.uuid4().hex[:12]}"
    now = datetime.utcnow().isoformat()
    
    cursor.execute("""
        INSERT INTO annotated_images 
        (id, claim_id, original_filename, stored_filename, image_path,
         image_width, image_height, complaint_type, submitted_by, submitted_at,
         status, maturity_level, ai_model_used, tenant_id, project_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        image_id, claim_id, original_filename, stored_filename, image_path,
        image_width, image_height, complaint_type, submitted_by, now,
        AnnotationStatus.UNVERIFIED.value, maturity_level, ai_model_used,
        tenant_id, project_id
    ))
    
    conn.commit()
    conn.close()
    
    return get_annotated_image(image_id)


def get_annotated_image(image_id: str) -> Optional[dict]:
    """Get an annotated image by ID."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM annotated_images WHERE id = ?", (image_id,))
    row = cursor.fetchone()
    conn.close()
    
    return dict(row) if row else None


def get_annotated_image_with_boxes(image_id: str) -> Optional[dict]:
    """Get an annotated image with its bounding boxes."""
    image = get_annotated_image(image_id)
    if not image:
        return None
    
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT bb.*, voc.name as class_name, voc.display_name, voc.color
        FROM bounding_boxes bb
        JOIN visual_object_classes voc ON bb.visual_object_class_id = voc.id
        WHERE bb.image_id = ?
        ORDER BY bb.created_at
    """, (image_id,))
    
    boxes = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    image['bounding_boxes'] = boxes
    return image


def get_images_by_status(
    status: AnnotationStatus,
    tenant_id: str = None,
    project_id: str = None,
    limit: int = 100,
    offset: int = 0
) -> List[dict]:
    """Get images by annotation status."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM annotated_images WHERE status = ?"
    params = [status.value]
    
    if tenant_id:
        query += " AND tenant_id = ?"
        params.append(tenant_id)
    if project_id:
        query += " AND project_id = ?"
        params.append(project_id)
    
    query += " ORDER BY submitted_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def get_validation_queue(
    tenant_id: str = None,
    limit: int = 50
) -> List[dict]:
    """Get images pending validation with their bounding boxes."""
    images = get_images_by_status(
        AnnotationStatus.UNVERIFIED,
        tenant_id=tenant_id,
        limit=limit
    )
    
    return [get_annotated_image_with_boxes(img['id']) for img in images]


def update_image_status(
    image_id: str,
    status: AnnotationStatus,
    reviewed_by: str,
    review_notes: str = None
) -> Optional[dict]:
    """Update the status of an annotated image after review."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    now = datetime.utcnow().isoformat()
    
    cursor.execute("""
        UPDATE annotated_images
        SET status = ?, reviewed_by = ?, reviewed_at = ?, review_notes = ?
        WHERE id = ?
    """, (status.value, reviewed_by, now, review_notes, image_id))
    
    conn.commit()
    conn.close()
    
    return get_annotated_image(image_id)


def get_training_ready_images(
    tenant_id: str = "default",
    project_id: str = "default"
) -> List[dict]:
    """Get all images approved for training."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM annotated_images
        WHERE status = ? AND tenant_id = ? AND project_id = ?
        ORDER BY reviewed_at DESC
    """, (AnnotationStatus.APPROVED.value, tenant_id, project_id))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


# ============================================================
# BOUNDING BOX OPERATIONS
# ============================================================

def add_bounding_box(
    image_id: str,
    visual_object_class_id: str,
    x_center: float,
    y_center: float,
    width: float,
    height: float,
    confidence: float = None,
    is_ai_generated: bool = False
) -> dict:
    """Add a bounding box to an image."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    box_id = f"box-{uuid.uuid4().hex[:8]}"
    now = datetime.utcnow().isoformat()
    
    cursor.execute("""
        INSERT INTO bounding_boxes 
        (id, image_id, visual_object_class_id, x_center, y_center, width, height,
         confidence, is_ai_generated, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        box_id, image_id, visual_object_class_id, x_center, y_center,
        width, height, confidence, 1 if is_ai_generated else 0, now
    ))
    
    conn.commit()
    conn.close()
    
    return get_bounding_box(box_id)


def get_bounding_box(box_id: str) -> Optional[dict]:
    """Get a bounding box by ID."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT bb.*, voc.name as class_name, voc.display_name, voc.color
        FROM bounding_boxes bb
        JOIN visual_object_classes voc ON bb.visual_object_class_id = voc.id
        WHERE bb.id = ?
    """, (box_id,))
    row = cursor.fetchone()
    conn.close()
    
    return dict(row) if row else None


def get_boxes_for_image(image_id: str) -> List[dict]:
    """Get all bounding boxes for an image."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT bb.*, voc.name as class_name, voc.display_name, voc.color
        FROM bounding_boxes bb
        JOIN visual_object_classes voc ON bb.visual_object_class_id = voc.id
        WHERE bb.image_id = ?
        ORDER BY bb.created_at
    """, (image_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def update_bounding_box(box_id: str, **kwargs) -> Optional[dict]:
    """Update a bounding box."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    allowed_fields = ['visual_object_class_id', 'x_center', 'y_center', 
                      'width', 'height', 'is_user_corrected']
    updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
    
    if not updates:
        conn.close()
        return get_bounding_box(box_id)
    
    set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
    values = list(updates.values()) + [box_id]
    
    cursor.execute(f"UPDATE bounding_boxes SET {set_clause} WHERE id = ?", values)
    conn.commit()
    conn.close()
    
    return get_bounding_box(box_id)


def delete_bounding_box(box_id: str) -> bool:
    """Delete a bounding box."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM bounding_boxes WHERE id = ?", (box_id,))
    deleted = cursor.rowcount > 0
    
    conn.commit()
    conn.close()
    
    return deleted


def clear_image_boxes(image_id: str) -> int:
    """Delete all bounding boxes for an image."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM bounding_boxes WHERE image_id = ?", (image_id,))
    count = cursor.rowcount
    
    conn.commit()
    conn.close()
    
    return count


# ============================================================
# DATASET OPERATIONS
# ============================================================

def create_dataset(
    name: str,
    description: str = None,
    tenant_id: str = "default",
    project_id: str = "default",
    created_by: str = None,
    min_samples_threshold: int = 50
) -> dict:
    """Create a new dataset with automatic versioning."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    # Get next version number
    cursor.execute("""
        SELECT version FROM datasets 
        WHERE tenant_id = ? AND project_id = ? AND name = ?
        ORDER BY created_at DESC LIMIT 1
    """, (tenant_id, project_id, name))
    
    row = cursor.fetchone()
    if row:
        # Parse version and increment
        current_version = row['version']
        try:
            version_num = int(current_version.replace('v', ''))
            new_version = f"v{version_num + 1}"
        except:
            new_version = "v2"
    else:
        new_version = "v1"
    
    dataset_id = f"ds-{uuid.uuid4().hex[:12]}"
    now = datetime.utcnow().isoformat()
    
    cursor.execute("""
        INSERT INTO datasets 
        (id, name, version, description, tenant_id, project_id, status,
         created_at, updated_at, created_by, min_samples_threshold)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        dataset_id, name, new_version, description, tenant_id, project_id,
        DatasetStatus.DRAFT.value, now, now, created_by, min_samples_threshold
    ))
    
    conn.commit()
    conn.close()
    
    return get_dataset(dataset_id)


def get_dataset(dataset_id: str) -> Optional[dict]:
    """Get a dataset by ID."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        data = dict(row)
        if data.get('classes_json'):
            data['classes'] = json.loads(data['classes_json'])
        return data
    return None


def get_all_datasets(
    tenant_id: str = None,
    project_id: str = None
) -> List[dict]:
    """Get all datasets with optional filtering."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM datasets WHERE 1=1"
    params = []
    
    if tenant_id:
        query += " AND tenant_id = ?"
        params.append(tenant_id)
    if project_id:
        query += " AND project_id = ?"
        params.append(project_id)
    
    query += " ORDER BY created_at DESC"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for row in rows:
        data = dict(row)
        if data.get('classes_json'):
            data['classes'] = json.loads(data['classes_json'])
        results.append(data)
    
    return results


def add_image_to_dataset(
    dataset_id: str,
    image_id: str,
    split: str = "train"
) -> bool:
    """Add an approved image to a dataset."""
    # Verify image is approved
    image = get_annotated_image(image_id)
    if not image or image['status'] != AnnotationStatus.APPROVED.value:
        logger.warning(f"Cannot add non-approved image {image_id} to dataset")
        return False
    
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT OR IGNORE INTO dataset_images (dataset_id, image_id, split, added_at)
            VALUES (?, ?, ?, ?)
        """, (dataset_id, image_id, split, datetime.utcnow().isoformat()))
        
        # Update image count
        cursor.execute("""
            UPDATE datasets 
            SET image_count = (SELECT COUNT(*) FROM dataset_images WHERE dataset_id = ?),
                updated_at = ?
            WHERE id = ?
        """, (dataset_id, datetime.utcnow().isoformat(), dataset_id))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error adding image to dataset: {e}")
        conn.close()
        return False


def get_dataset_images(dataset_id: str, split: str = None) -> List[dict]:
    """Get all images in a dataset."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT ai.*, di.split, di.added_at as added_to_dataset_at
        FROM annotated_images ai
        JOIN dataset_images di ON ai.id = di.image_id
        WHERE di.dataset_id = ?
    """
    params = [dataset_id]
    
    if split:
        query += " AND di.split = ?"
        params.append(split)
    
    query += " ORDER BY di.added_at"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def update_dataset_classes(dataset_id: str, classes: List[dict]) -> bool:
    """Update the class list for a dataset."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE datasets
        SET classes_json = ?, class_count = ?, updated_at = ?
        WHERE id = ?
    """, (json.dumps(classes), len(classes), datetime.utcnow().isoformat(), dataset_id))
    
    conn.commit()
    conn.close()
    
    return True


def update_dataset_status(dataset_id: str, status: DatasetStatus) -> Optional[dict]:
    """Update the status of a dataset."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE datasets
        SET status = ?, updated_at = ?
        WHERE id = ?
    """, (status.value, datetime.utcnow().isoformat(), dataset_id))
    
    conn.commit()
    conn.close()
    
    return get_dataset(dataset_id)


# ============================================================
# TRAINED MODEL OPERATIONS
# ============================================================

def create_trained_model(
    name: str,
    dataset_id: str,
    model_type: str = "yolov8n",
    epochs: int = 100,
    batch_size: int = 16,
    image_size: int = 640,
    created_by: str = None
) -> dict:
    """Create a new trained model record."""
    dataset = get_dataset(dataset_id)
    if not dataset:
        raise ValueError(f"Dataset {dataset_id} not found")
    
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    # Get next version for this model name
    cursor.execute("""
        SELECT version FROM trained_models 
        WHERE name = ?
        ORDER BY created_at DESC LIMIT 1
    """, (name,))
    
    row = cursor.fetchone()
    if row:
        try:
            version_num = int(row['version'].replace('v', ''))
            new_version = f"v{version_num + 1}"
        except:
            new_version = "v2"
    else:
        new_version = "v1"
    
    model_id = f"model-{uuid.uuid4().hex[:12]}"
    now = datetime.utcnow().isoformat()
    
    cursor.execute("""
        INSERT INTO trained_models 
        (id, name, version, dataset_id, dataset_version, model_type,
         epochs, batch_size, image_size, status, created_at, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        model_id, name, new_version, dataset_id, dataset['version'],
        model_type, epochs, batch_size, image_size,
        TrainingStatus.QUEUED.value, now, created_by
    ))
    
    conn.commit()
    conn.close()
    
    return get_trained_model(model_id)


def get_trained_model(model_id: str) -> Optional[dict]:
    """Get a trained model by ID."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM trained_models WHERE id = ?", (model_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        data = dict(row)
        if data.get('metrics_json'):
            data['metrics'] = json.loads(data['metrics_json'])
        return data
    return None


def get_all_trained_models(dataset_id: str = None) -> List[dict]:
    """Get all trained models with optional dataset filtering."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    if dataset_id:
        cursor.execute(
            "SELECT * FROM trained_models WHERE dataset_id = ? ORDER BY created_at DESC",
            (dataset_id,)
        )
    else:
        cursor.execute("SELECT * FROM trained_models ORDER BY created_at DESC")
    
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for row in rows:
        data = dict(row)
        if data.get('metrics_json'):
            data['metrics'] = json.loads(data['metrics_json'])
        results.append(data)
    
    return results


def update_trained_model(model_id: str, **kwargs) -> Optional[dict]:
    """Update a trained model."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    allowed_fields = ['status', 'model_path', 'weights_path', 'metrics_json',
                      'training_log', 'started_at', 'completed_at', 'is_active']
    updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
    
    if not updates:
        conn.close()
        return get_trained_model(model_id)
    
    # Convert metrics dict to JSON if needed
    if 'metrics' in kwargs and 'metrics_json' not in updates:
        updates['metrics_json'] = json.dumps(kwargs['metrics'])
    
    set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
    values = list(updates.values()) + [model_id]
    
    cursor.execute(f"UPDATE trained_models SET {set_clause} WHERE id = ?", values)
    conn.commit()
    conn.close()
    
    return get_trained_model(model_id)


def set_active_model(model_id: str) -> bool:
    """Set a model as the active one (deactivates others)."""
    model = get_trained_model(model_id)
    if not model:
        return False
    
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    # Deactivate all models
    cursor.execute("UPDATE trained_models SET is_active = 0")
    
    # Activate the specified model
    cursor.execute("UPDATE trained_models SET is_active = 1 WHERE id = ?", (model_id,))
    
    conn.commit()
    conn.close()
    
    return True


def get_active_model() -> Optional[dict]:
    """Get the currently active model."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM trained_models WHERE is_active = 1 LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    
    if row:
        data = dict(row)
        if data.get('metrics_json'):
            data['metrics'] = json.loads(data['metrics_json'])
        return data
    return None


# ============================================================
# TRAINING JOB OPERATIONS
# ============================================================

def create_training_job(model_id: str, dataset_id: str) -> dict:
    """Create a new training job."""
    model = get_trained_model(model_id)
    if not model:
        raise ValueError(f"Model {model_id} not found")
    
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    job_id = f"job-{uuid.uuid4().hex[:12]}"
    now = datetime.utcnow().isoformat()
    
    cursor.execute("""
        INSERT INTO training_jobs 
        (id, model_id, dataset_id, status, total_epochs, queued_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (job_id, model_id, dataset_id, TrainingStatus.QUEUED.value, 
          model['epochs'], now))
    
    conn.commit()
    conn.close()
    
    return get_training_job(job_id)


def get_training_job(job_id: str) -> Optional[dict]:
    """Get a training job by ID."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM training_jobs WHERE id = ?", (job_id,))
    row = cursor.fetchone()
    conn.close()
    
    return dict(row) if row else None


def get_pending_training_jobs() -> List[dict]:
    """Get all queued training jobs."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM training_jobs 
        WHERE status = ? 
        ORDER BY queued_at ASC
    """, (TrainingStatus.QUEUED.value,))
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def update_training_job(job_id: str, **kwargs) -> Optional[dict]:
    """Update a training job."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    allowed_fields = ['status', 'progress', 'current_epoch', 'error_message',
                      'worker_id', 'started_at', 'completed_at']
    updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
    
    if not updates:
        conn.close()
        return get_training_job(job_id)
    
    set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
    values = list(updates.values()) + [job_id]
    
    cursor.execute(f"UPDATE training_jobs SET {set_clause} WHERE id = ?", values)
    conn.commit()
    conn.close()
    
    return get_training_job(job_id)


# ============================================================
# DATASET IMPORT OPERATIONS
# ============================================================

def create_dataset_import(
    source_format: str,
    source_path: str,
    target_dataset_id: str = None,
    class_mapping: dict = None,
    imported_by: str = None
) -> dict:
    """Create a dataset import record."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    import_id = f"import-{uuid.uuid4().hex[:8]}"
    
    cursor.execute("""
        INSERT INTO dataset_imports 
        (id, source_format, source_path, target_dataset_id, class_mapping_json, imported_by)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        import_id, source_format, source_path, target_dataset_id,
        json.dumps(class_mapping) if class_mapping else None, imported_by
    ))
    
    conn.commit()
    conn.close()
    
    return get_dataset_import(import_id)


def get_dataset_import(import_id: str) -> Optional[dict]:
    """Get a dataset import by ID."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM dataset_imports WHERE id = ?", (import_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        data = dict(row)
        if data.get('class_mapping_json'):
            data['class_mapping'] = json.loads(data['class_mapping_json'])
        if data.get('errors_json'):
            data['errors'] = json.loads(data['errors_json'])
        return data
    return None


def update_dataset_import(import_id: str, **kwargs) -> Optional[dict]:
    """Update a dataset import."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    allowed_fields = ['status', 'target_dataset_id', 'imported_images',
                      'imported_annotations', 'errors_json', 'imported_at']
    updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
    
    if 'errors' in kwargs and 'errors_json' not in updates:
        updates['errors_json'] = json.dumps(kwargs['errors'])
    
    if not updates:
        conn.close()
        return get_dataset_import(import_id)
    
    set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
    values = list(updates.values()) + [import_id]
    
    cursor.execute(f"UPDATE dataset_imports SET {set_clause} WHERE id = ?", values)
    conn.commit()
    conn.close()
    
    return get_dataset_import(import_id)


# ============================================================
# AUGMENTATION CONFIG OPERATIONS
# ============================================================

def create_augmentation_config(name: str, config: dict, is_default: bool = False) -> dict:
    """Create an augmentation configuration."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    config_id = f"aug-{uuid.uuid4().hex[:8]}"
    now = datetime.utcnow().isoformat()
    
    if is_default:
        # Remove default from existing configs
        cursor.execute("UPDATE augmentation_configs SET is_default = 0")
    
    cursor.execute("""
        INSERT INTO augmentation_configs (id, name, config_json, is_default, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (config_id, name, json.dumps(config), 1 if is_default else 0, now))
    
    conn.commit()
    conn.close()
    
    return get_augmentation_config(config_id)


def get_augmentation_config(config_id: str) -> Optional[dict]:
    """Get an augmentation config by ID."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM augmentation_configs WHERE id = ?", (config_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        data = dict(row)
        data['config'] = json.loads(data['config_json'])
        return data
    return None


def get_default_augmentation_config() -> Optional[dict]:
    """Get the default augmentation configuration."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM augmentation_configs WHERE is_default = 1 LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    
    if row:
        data = dict(row)
        data['config'] = json.loads(data['config_json'])
        return data
    return None


# ============================================================
# STATISTICS
# ============================================================

def get_visual_dataset_stats(tenant_id: str = None) -> dict:
    """Get comprehensive statistics for visual datasets."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    # Total images by status
    query = "SELECT status, COUNT(*) as count FROM annotated_images"
    if tenant_id:
        query += f" WHERE tenant_id = '{tenant_id}'"
    query += " GROUP BY status"
    
    cursor.execute(query)
    status_counts = {row['status']: row['count'] for row in cursor.fetchall()}
    
    # Total bounding boxes
    cursor.execute("SELECT COUNT(*) as count FROM bounding_boxes")
    total_boxes = cursor.fetchone()['count']
    
    # Total datasets
    cursor.execute("SELECT COUNT(*) as count FROM datasets")
    total_datasets = cursor.fetchone()['count']
    
    # Total trained models
    cursor.execute("SELECT COUNT(*) as count FROM trained_models")
    total_models = cursor.fetchone()['count']
    
    # Visual object class usage
    cursor.execute("""
        SELECT voc.name, voc.display_name, COUNT(bb.id) as usage_count
        FROM visual_object_classes voc
        LEFT JOIN bounding_boxes bb ON voc.id = bb.visual_object_class_id
        GROUP BY voc.id
        ORDER BY usage_count DESC
    """)
    class_usage = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    
    return {
        "images_by_status": status_counts,
        "total_images": sum(status_counts.values()),
        "total_bounding_boxes": total_boxes,
        "total_datasets": total_datasets,
        "total_trained_models": total_models,
        "class_usage": class_usage,
        "pending_validation": status_counts.get('unverified', 0),
        "ready_for_training": status_counts.get('approved', 0)
    }


# ============================================================
# INITIALIZE DEFAULT DATA
# ============================================================

def _initialize_default_visual_objects():
    """Initialize default visual object classes for common industrial scenarios."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    # Check if already initialized
    cursor.execute("SELECT COUNT(*) FROM visual_object_classes")
    if cursor.fetchone()[0] > 0:
        conn.close()
        return
    
    default_classes = [
        # Maintenance-related objects
        ("pipe_leak", "Fuite de tuyau", "Visible water or fluid leak from pipes", "#3B82F6"),
        ("broken_cable", "Câble cassé", "Damaged or severed electrical/data cable", "#EF4444"),
        ("rust_corrosion", "Rouille/Corrosion", "Visible rust or corrosion on surfaces", "#F97316"),
        ("crack", "Fissure", "Crack in wall, floor, or equipment", "#8B5CF6"),
        ("broken_machine_part", "Pièce machine cassée", "Broken or damaged machine component", "#EC4899"),
        
        # Quality-related objects
        ("defective_product", "Produit défectueux", "Product with visible defects", "#A855F7"),
        ("contamination", "Contamination", "Foreign material or contamination", "#6366F1"),
        ("misalignment", "Désalignement", "Misaligned parts or components", "#14B8A6"),
        
        # Safety (HSE) objects
        ("spill", "Déversement", "Liquid spill on floor or surface", "#22C55E"),
        ("obstacle", "Obstacle", "Blocking object in passage or work area", "#EAB308"),
        ("missing_guard", "Protection manquante", "Missing safety guard or barrier", "#EF4444"),
        ("damaged_ppe", "EPI endommagé", "Damaged personal protective equipment", "#F97316"),
        
        # Logistics objects
        ("damaged_package", "Colis endommagé", "Damaged shipping package or container", "#06B6D4"),
        ("incorrect_label", "Étiquette incorrecte", "Wrong or illegible label", "#8B5CF6"),
        ("overloaded_shelf", "Étagère surchargée", "Overloaded storage shelf", "#F59E0B"),
        
        # IT/Equipment objects
        ("broken_screen", "Écran cassé", "Cracked or broken display screen", "#3B82F6"),
        ("loose_connection", "Connexion lâche", "Loose cable or connector", "#6366F1"),
        ("overheating", "Surchauffe", "Signs of overheating (discoloration, smoke)", "#EF4444"),
    ]
    
    now = datetime.utcnow().isoformat()
    
    for name, display_name, description, color in default_classes:
        class_id = f"voc-{uuid.uuid4().hex[:8]}"
        cursor.execute("""
            INSERT INTO visual_object_classes 
            (id, name, display_name, description, color, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (class_id, name, display_name, description, color, now, now))
    
    conn.commit()
    conn.close()
    logger.info(f"Created {len(default_classes)} default visual object classes")


def _initialize_default_mappings():
    """Initialize default complaint type to visual object mappings."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    # Check if already initialized
    cursor.execute("SELECT COUNT(*) FROM complaint_visual_mapping")
    if cursor.fetchone()[0] > 0:
        conn.close()
        return
    
    # Get all visual object classes
    cursor.execute("SELECT id, name FROM visual_object_classes")
    classes = {row['name']: row['id'] for row in cursor.fetchall()}
    
    if not classes:
        conn.close()
        return
    
    # Define default mappings
    default_mappings = {
        "Maintenance": ["pipe_leak", "broken_cable", "rust_corrosion", "crack", "broken_machine_part"],
        "Qualité": ["defective_product", "contamination", "misalignment", "crack"],
        "HSE": ["spill", "obstacle", "missing_guard", "damaged_ppe"],
        "Logistique": ["damaged_package", "incorrect_label", "overloaded_shelf"],
        "IT": ["broken_screen", "loose_connection", "overheating", "broken_cable"],
        "SAV": ["defective_product", "broken_machine_part", "damaged_package"],
    }
    
    now = datetime.utcnow().isoformat()
    
    for complaint_type, object_names in default_mappings.items():
        for obj_name in object_names:
            if obj_name in classes:
                cursor.execute("""
                    INSERT OR IGNORE INTO complaint_visual_mapping 
                    (complaint_type, visual_object_class_id, created_at)
                    VALUES (?, ?, ?)
                """, (complaint_type, classes[obj_name], now))
    
    conn.commit()
    conn.close()
    logger.info("Created default complaint type to visual object mappings")


def _initialize_default_augmentation():
    """Initialize default augmentation configuration."""
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    # Check if already initialized
    cursor.execute("SELECT COUNT(*) FROM augmentation_configs")
    if cursor.fetchone()[0] > 0:
        conn.close()
        return
    
    default_config = {
        "horizontal_flip": {"enabled": True, "probability": 0.5},
        "vertical_flip": {"enabled": False, "probability": 0.0},
        "rotation": {"enabled": True, "degrees": 15},
        "brightness": {"enabled": True, "factor": 0.2},
        "contrast": {"enabled": True, "factor": 0.2},
        "saturation": {"enabled": True, "factor": 0.2},
        "hue": {"enabled": False, "factor": 0.1},
        "scale": {"enabled": True, "min": 0.8, "max": 1.2},
        "translate": {"enabled": True, "factor": 0.1},
        "mosaic": {"enabled": True, "probability": 0.5},
        "mixup": {"enabled": False, "probability": 0.0},
        "multiplier": 3  # Create 3x augmented samples
    }
    
    config_id = f"aug-{uuid.uuid4().hex[:8]}"
    now = datetime.utcnow().isoformat()
    
    cursor.execute("""
        INSERT INTO augmentation_configs (id, name, config_json, is_default, created_at)
        VALUES (?, ?, ?, 1, ?)
    """, (config_id, "Default Augmentation", json.dumps(default_config), now))
    
    conn.commit()
    conn.close()
    logger.info("Created default augmentation configuration")


# Initialize default data
_initialize_default_visual_objects()
_initialize_default_mappings()
_initialize_default_augmentation()
