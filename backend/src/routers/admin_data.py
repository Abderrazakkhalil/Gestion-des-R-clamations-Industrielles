"""
Admin Data Management Router - API endpoints for admin data management.
Handles reading annotations from data/annotations, import, and training triggers.
"""

import json
import logging
import os
import shutil
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from ..core.config import settings
from ..core.security import require_admin

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin-data", tags=["Admin Data Management"])

# Paths
ANNOTATIONS_IMAGES_PATH = settings.raw_images_full_path
ANNOTATIONS_LABELS_PATH = settings.yolo_labels_full_path
YOLO_MODEL_PATH = Path(__file__).parent.parent.parent.parent / "models" / "yolo_trained"

# Training threshold
TRAINING_THRESHOLD = 1000


# ============================================================
# SCHEMAS
# ============================================================

class AnnotationEntry(BaseModel):
    """Represents a single annotation entry (image + label + class)."""
    id: str
    image_filename: str
    image_path: str
    label_filename: str
    classes: List[str]
    bounding_boxes_count: int
    submission_id: Optional[str] = None
    predicted_category: Optional[str] = None
    description: Optional[str] = None
    created_at: Optional[str] = None


class DatasetStats(BaseModel):
    """Dataset statistics."""
    total_rows: int
    total_images: int
    total_labels: int
    total_bounding_boxes: int
    classes_distribution: dict
    training_ready: bool
    rows_needed_for_training: int
    progress_percentage: float


class ImportResult(BaseModel):
    """Result of a data import operation."""
    imported: int
    errors: int
    error_details: List[str] = []


class TrainingTriggerResponse(BaseModel):
    """Response for training trigger."""
    success: bool
    message: str
    job_id: Optional[str] = None


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def parse_yolo_label(content: str) -> List[dict]:
    """Parse YOLO format label content."""
    boxes = []
    lines = content.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        parts = line.split()
        if len(parts) >= 5:
            try:
                boxes.append({
                    "class_id": int(parts[0]),
                    "x_center": float(parts[1]),
                    "y_center": float(parts[2]),
                    "width": float(parts[3]),
                    "height": float(parts[4])
                })
            except (ValueError, IndexError):
                continue
    
    return boxes


def get_metadata_from_json(json_path: Path) -> dict:
    """Read metadata from JSON file if exists."""
    if json_path.exists():
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def scan_annotations_directory() -> List[dict]:
    """
    Scan the data/annotations directory and return all annotation entries.
    Each entry = image + label file.
    """
    entries = []
    
    # Ensure directories exist
    ANNOTATIONS_IMAGES_PATH.mkdir(parents=True, exist_ok=True)
    ANNOTATIONS_LABELS_PATH.mkdir(parents=True, exist_ok=True)
    
    # Get all image files
    image_extensions = {'.jpg', '.jpeg', '.png', '.webp'}
    image_files = {}
    
    for file in ANNOTATIONS_IMAGES_PATH.iterdir():
        if file.is_file() and file.suffix.lower() in image_extensions:
            image_files[file.stem] = file
    
    # Match with label files
    for stem, image_path in image_files.items():
        label_path = ANNOTATIONS_LABELS_PATH / f"{stem}.txt"
        json_path = ANNOTATIONS_LABELS_PATH / f"{stem}.json"
        
        if label_path.exists():
            # Parse label file
            try:
                label_content = label_path.read_text(encoding='utf-8')
                boxes = parse_yolo_label(label_content)
                
                # Get unique class IDs
                class_ids = list(set(box["class_id"] for box in boxes))
                
                # Get metadata from JSON if available
                metadata = get_metadata_from_json(json_path)
                
                # Get file creation time
                created_at = datetime.fromtimestamp(
                    image_path.stat().st_ctime
                ).isoformat()
                
                entries.append({
                    "id": stem,
                    "image_filename": image_path.name,
                    "image_path": f"/static/images/{image_path.name}",
                    "label_filename": label_path.name,
                    "classes": [str(cid) for cid in class_ids],
                    "bounding_boxes_count": len(boxes),
                    "submission_id": metadata.get("submission_id"),
                    "predicted_category": metadata.get("predicted_category"),
                    "description": metadata.get("description", "")[:200] if metadata.get("description") else None,
                    "created_at": created_at
                })
            except Exception as e:
                logger.warning(f"Failed to parse label for {stem}: {e}")
                continue
    
    # Sort by creation date (newest first)
    entries.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    
    return entries


def calculate_dataset_stats(entries: List[dict]) -> dict:
    """Calculate statistics from annotation entries."""
    total_rows = len(entries)
    total_bounding_boxes = sum(e["bounding_boxes_count"] for e in entries)
    
    # Count class distribution
    classes_count = {}
    for entry in entries:
        for class_id in entry["classes"]:
            classes_count[class_id] = classes_count.get(class_id, 0) + 1
    
    # Training readiness
    training_ready = total_rows >= TRAINING_THRESHOLD
    rows_needed = max(0, TRAINING_THRESHOLD - total_rows)
    progress = min(100.0, (total_rows / TRAINING_THRESHOLD) * 100)
    
    return {
        "total_rows": total_rows,
        "total_images": total_rows,
        "total_labels": total_rows,
        "total_bounding_boxes": total_bounding_boxes,
        "classes_distribution": classes_count,
        "training_ready": training_ready,
        "rows_needed_for_training": rows_needed,
        "progress_percentage": round(progress, 1)
    }


# ============================================================
# ENDPOINTS
# ============================================================

@router.get(
    "/annotations",
    summary="Get all annotations from data/annotations (Admin only)"
)
async def list_annotations(
    page: int = 1,
    page_size: int = 50,
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Get all annotation entries from the data/annotations directory.
    Each entry represents an image + label + class (1 row).
    """
    entries = scan_annotations_directory()
    
    # Pagination
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    paginated_entries = entries[start_idx:end_idx]
    
    return {
        "entries": paginated_entries,
        "total": len(entries),
        "page": page,
        "page_size": page_size,
        "total_pages": (len(entries) + page_size - 1) // page_size
    }


@router.get(
    "/stats",
    response_model=DatasetStats,
    summary="Get dataset statistics (Admin only)"
)
async def get_dataset_stats(
    current_user: dict = Depends(require_admin)
) -> DatasetStats:
    """
    Get statistics about the current dataset.
    Returns counts, class distribution, and training readiness.
    """
    entries = scan_annotations_directory()
    stats = calculate_dataset_stats(entries)
    return DatasetStats(**stats)


@router.post(
    "/import",
    response_model=ImportResult,
    summary="Import dataset from local file (Admin only)"
)
async def import_dataset(
    file: UploadFile = File(..., description="ZIP, CSV or JSON file to import"),
    current_user: dict = Depends(require_admin)
) -> ImportResult:
    """
    Import a dataset from a local file.
    
    Supported formats:
    - **ZIP**: Must contain images/ and labels/ folders with YOLO format
    - **CSV**: Must have columns: image_path, label_path (or inline YOLO format)
    - **JSON**: Array of annotation objects
    
    Files are imported directly into data/annotations directory.
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file provided"
        )
    
    filename = file.filename.lower()
    imported = 0
    errors = 0
    error_details = []
    
    try:
        if filename.endswith('.zip'):
            # Handle ZIP import
            imported, errors, error_details = await _import_zip(file)
        elif filename.endswith('.csv'):
            # Handle CSV import
            imported, errors, error_details = await _import_csv(file)
        elif filename.endswith('.json'):
            # Handle JSON import
            imported, errors, error_details = await _import_json(file)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file format. Use ZIP, CSV, or JSON."
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Import failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Import failed: {str(e)}"
        )
    
    return ImportResult(
        imported=imported,
        errors=errors,
        error_details=error_details[:20]
    )


async def _import_zip(file: UploadFile) -> tuple:
    """Import from ZIP file containing images/ and labels/ folders."""
    imported = 0
    errors = 0
    error_details = []
    
    # Save to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    
    try:
        with zipfile.ZipFile(tmp_path, 'r') as zf:
            # Find all files
            all_files = zf.namelist()
            
            # Identify image and label files
            image_extensions = {'.jpg', '.jpeg', '.png', '.webp'}
            images = {}
            labels = {}
            
            for filepath in all_files:
                if filepath.endswith('/'):
                    continue
                
                path = Path(filepath)
                stem = path.stem
                ext = path.suffix.lower()
                
                # Check if it's in images folder or is an image
                if ext in image_extensions:
                    images[stem] = filepath
                elif ext == '.txt':
                    labels[stem] = filepath
            
            # Match and import pairs
            for stem, image_file in images.items():
                if stem not in labels:
                    errors += 1
                    error_details.append(f"No label for: {image_file}")
                    continue
                
                label_file = labels[stem]
                
                try:
                    # Extract image
                    image_data = zf.read(image_file)
                    ext = Path(image_file).suffix
                    dest_image = ANNOTATIONS_IMAGES_PATH / f"{stem}{ext}"
                    dest_image.write_bytes(image_data)
                    
                    # Extract label
                    label_data = zf.read(label_file).decode('utf-8')
                    dest_label = ANNOTATIONS_LABELS_PATH / f"{stem}.txt"
                    dest_label.write_text(label_data, encoding='utf-8')
                    
                    imported += 1
                except Exception as e:
                    errors += 1
                    error_details.append(f"Failed to import {stem}: {str(e)}")
    finally:
        os.unlink(tmp_path)
    
    return imported, errors, error_details


async def _import_csv(file: UploadFile) -> tuple:
    """Import from CSV file."""
    import csv
    import io
    
    content = await file.read()
    text = content.decode('utf-8')
    
    imported = 0
    errors = 0
    error_details = []
    
    reader = csv.DictReader(io.StringIO(text))
    
    for row in reader:
        try:
            # Expect columns: id, image_data (base64), label_data
            # Or: id, yolo_format (class x y w h)
            row_id = row.get('id', f"import_{imported}")
            
            if 'yolo_format' in row:
                # Create label from inline format
                label_content = row['yolo_format']
                dest_label = ANNOTATIONS_LABELS_PATH / f"{row_id}.txt"
                dest_label.write_text(label_content, encoding='utf-8')
                imported += 1
            else:
                errors += 1
                error_details.append(f"Row missing required columns")
        except Exception as e:
            errors += 1
            error_details.append(f"Row error: {str(e)}")
    
    return imported, errors, error_details


async def _import_json(file: UploadFile) -> tuple:
    """Import from JSON file."""
    content = await file.read()
    data = json.loads(content.decode('utf-8'))
    
    imported = 0
    errors = 0
    error_details = []
    
    if not isinstance(data, list):
        data = [data]
    
    for item in data:
        try:
            item_id = item.get('id', f"import_{imported}")
            
            if 'labels' in item:
                # Create label file from labels array
                lines = []
                for label in item['labels']:
                    class_id = label.get('class_id', 0)
                    x = label.get('x_center', 0)
                    y = label.get('y_center', 0)
                    w = label.get('width', 0)
                    h = label.get('height', 0)
                    lines.append(f"{class_id} {x} {y} {w} {h}")
                
                label_content = '\n'.join(lines)
                dest_label = ANNOTATIONS_LABELS_PATH / f"{item_id}.txt"
                dest_label.write_text(label_content, encoding='utf-8')
                imported += 1
        except Exception as e:
            errors += 1
            error_details.append(f"Item error: {str(e)}")
    
    return imported, errors, error_details


@router.get(
    "/training-status",
    summary="Get training readiness status (Admin only)"
)
async def get_training_status(
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Check if the dataset is ready for training.
    Returns the current row count and whether training can be triggered.
    """
    entries = scan_annotations_directory()
    total_rows = len(entries)
    
    return {
        "total_rows": total_rows,
        "threshold": TRAINING_THRESHOLD,
        "training_ready": total_rows >= TRAINING_THRESHOLD,
        "rows_needed": max(0, TRAINING_THRESHOLD - total_rows),
        "progress_percentage": min(100.0, (total_rows / TRAINING_THRESHOLD) * 100),
        "yolo_model_path": str(YOLO_MODEL_PATH)
    }


@router.post(
    "/trigger-training",
    response_model=TrainingTriggerResponse,
    summary="Trigger YOLO training (Admin only)"
)
async def trigger_training(
    epochs: int = 100,
    batch_size: int = 16,
    model_type: str = "yolov8n",
    current_user: dict = Depends(require_admin)
) -> TrainingTriggerResponse:
    """
    Trigger YOLO model training.
    
    Only available if dataset has >= 1000 rows.
    Uses data from data/annotations directory.
    Model will be saved to models/yolo_trained.
    """
    entries = scan_annotations_directory()
    total_rows = len(entries)
    
    if total_rows < TRAINING_THRESHOLD:
        return TrainingTriggerResponse(
            success=False,
            message=f"Dataset not ready. Need {TRAINING_THRESHOLD - total_rows} more annotations.",
            job_id=None
        )
    
    try:
        # Import training service
        from ..services.yolo_training_service import start_training, get_trainer
        from ..core.visual_dataset_db import create_dataset, create_trained_model
        
        # Create a dataset record
        dataset = create_dataset(
            name=f"training_dataset_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            description=f"Auto-generated for training with {total_rows} annotations",
            tenant_id="default",
            project_id="default",
            created_by=current_user["id"]
        )
        
        # Create model record
        model = create_trained_model(
            name=f"yolo_model_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            dataset_id=dataset["id"],
            model_type=model_type,
            epochs=epochs,
            batch_size=batch_size,
            created_by=current_user["id"]
        )
        
        # Start training
        job_id = start_training(model["id"])
        
        return TrainingTriggerResponse(
            success=True,
            message=f"Training started with {total_rows} annotations",
            job_id=job_id
        )
    except Exception as e:
        logger.exception(f"Failed to start training: {e}")
        return TrainingTriggerResponse(
            success=False,
            message=f"Failed to start training: {str(e)}",
            job_id=None
        )


@router.delete(
    "/annotations/{annotation_id}",
    summary="Delete an annotation (Admin only)"
)
async def delete_annotation(
    annotation_id: str,
    current_user: dict = Depends(require_admin)
) -> dict:
    """Delete an annotation entry (image + label files)."""
    deleted_files = []
    
    # Find and delete image
    image_extensions = ['.jpg', '.jpeg', '.png', '.webp']
    for ext in image_extensions:
        image_path = ANNOTATIONS_IMAGES_PATH / f"{annotation_id}{ext}"
        if image_path.exists():
            image_path.unlink()
            deleted_files.append(image_path.name)
            break
    
    # Delete label file
    label_path = ANNOTATIONS_LABELS_PATH / f"{annotation_id}.txt"
    if label_path.exists():
        label_path.unlink()
        deleted_files.append(label_path.name)
    
    # Delete JSON metadata if exists
    json_path = ANNOTATIONS_LABELS_PATH / f"{annotation_id}.json"
    if json_path.exists():
        json_path.unlink()
        deleted_files.append(json_path.name)
    
    if not deleted_files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Annotation {annotation_id} not found"
        )
    
    return {
        "message": "Annotation deleted",
        "annotation_id": annotation_id,
        "deleted_files": deleted_files
    }
