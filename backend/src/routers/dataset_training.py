"""
Dataset & Training Router - API endpoints for dataset management and YOLO training.
Handles dataset creation, building, model training, and versioning.
"""

import json
import logging
from typing import Annotated, List, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query, Body, UploadFile, File, Form
from pydantic import BaseModel, Field

from ..core.security import get_current_user, require_admin
from ..core.visual_dataset_db import (
    # Datasets
    create_dataset,
    get_dataset,
    get_all_datasets,
    add_image_to_dataset,
    get_dataset_images,
    update_dataset_status,
    # Models
    create_trained_model,
    get_trained_model,
    get_all_trained_models,
    set_active_model,
    get_active_model,
    # Training Jobs
    get_training_job,
    get_pending_training_jobs,
    # Imports
    create_dataset_import,
    get_dataset_import,
    update_dataset_import,
    # Augmentation
    get_default_augmentation_config,
    create_augmentation_config,
    DatasetStatus,
    TrainingStatus,
)
from ..services.dataset_generator import (
    build_dataset_from_approved_images,
    auto_build_dataset_from_approved,
    get_dataset_info,
)
from ..services.yolo_training_service import (
    start_training,
    get_training_status,
    get_trainer,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/datasets", tags=["Datasets & Training"])


# ============================================================
# SCHEMAS
# ============================================================

class DatasetCreate(BaseModel):
    """Schema for creating a dataset."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    tenant_id: str = Field("default")
    project_id: str = Field("default")
    min_samples_threshold: int = Field(50, ge=10, le=10000)


class DatasetResponse(BaseModel):
    """Response schema for a dataset."""
    id: str
    name: str
    version: str
    description: Optional[str]
    tenant_id: str
    project_id: str
    status: str
    image_count: int
    class_count: int
    classes: Optional[List[dict]]
    created_at: str
    updated_at: str


class DatasetBuildRequest(BaseModel):
    """Request to build a dataset."""
    val_split: float = Field(0.2, ge=0.05, le=0.5)
    shuffle: bool = Field(True)


class TrainedModelCreate(BaseModel):
    """Schema for creating a trained model."""
    name: str = Field(..., min_length=1, max_length=100)
    dataset_id: str
    model_type: str = Field("yolov8n", description="YOLOv8 model variant")
    epochs: int = Field(100, ge=1, le=1000)
    batch_size: int = Field(16, ge=1, le=128)
    image_size: int = Field(640, ge=320, le=1280)


class TrainedModelResponse(BaseModel):
    """Response schema for a trained model."""
    id: str
    name: str
    version: str
    dataset_id: str
    dataset_version: str
    model_type: str
    status: str
    epochs: int
    batch_size: int
    image_size: int
    metrics: Optional[dict]
    is_active: bool
    created_at: str


class TrainingJobResponse(BaseModel):
    """Response schema for a training job."""
    id: str
    model_id: str
    dataset_id: str
    status: str
    progress: float
    current_epoch: int
    total_epochs: int
    error_message: Optional[str]
    queued_at: str
    started_at: Optional[str]
    completed_at: Optional[str]


class DatasetImportRequest(BaseModel):
    """Request to import an external dataset."""
    source_format: str = Field(..., description="Format: 'coco' or 'yolo'")
    class_mapping: Optional[dict] = Field(None, description="Mapping of source classes to target classes")
    target_dataset_name: str = Field(..., description="Name for the imported dataset")


class AugmentationConfigCreate(BaseModel):
    """Schema for creating an augmentation configuration."""
    name: str
    config: dict
    is_default: bool = False


# ============================================================
# DATASET ENDPOINTS
# ============================================================

@router.post(
    "",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new dataset (Admin only)"
)
async def create_new_dataset(
    data: DatasetCreate,
    current_user: dict = Depends(require_admin)
):
    """
    Create a new dataset for YOLO training.
    
    Datasets are automatically versioned (v1, v2, etc.) when created
    with the same name in the same tenant/project.
    """
    dataset = create_dataset(
        name=data.name,
        description=data.description,
        tenant_id=data.tenant_id,
        project_id=data.project_id,
        created_by=current_user["id"],
        min_samples_threshold=data.min_samples_threshold
    )
    
    logger.info(f"Dataset created: {dataset['id']} by {current_user['username']}")
    
    return dataset


@router.get(
    "",
    summary="List all datasets"
)
async def list_datasets(
    tenant_id: Optional[str] = None,
    project_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """List all datasets with optional filtering."""
    datasets = get_all_datasets(tenant_id=tenant_id, project_id=project_id)
    return {
        "datasets": datasets,
        "count": len(datasets)
    }


@router.get(
    "/{dataset_id}",
    summary="Get dataset details"
)
async def get_dataset_details(
    dataset_id: str,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get detailed information about a dataset."""
    info = get_dataset_info(dataset_id)
    if not info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found"
        )
    return info


@router.post(
    "/{dataset_id}/add-image",
    summary="Add an approved image to a dataset (Admin only)"
)
async def add_image_to_dataset_endpoint(
    dataset_id: str,
    image_id: str = Body(..., embed=True),
    split: str = Body("train", embed=True),
    current_user: dict = Depends(require_admin)
) -> dict:
    """Add an approved image to a dataset."""
    if split not in ["train", "val"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Split must be 'train' or 'val'"
        )
    
    success = add_image_to_dataset(dataset_id, image_id, split=split)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to add image. Image may not be approved or dataset not found."
        )
    
    return {
        "message": "Image added to dataset",
        "dataset_id": dataset_id,
        "image_id": image_id,
        "split": split
    }


@router.post(
    "/{dataset_id}/build",
    summary="Build a dataset for training (Admin only)"
)
async def build_dataset_endpoint(
    dataset_id: str,
    request: DatasetBuildRequest = Body(...),
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Build a YOLO-compatible dataset from approved images.
    
    This generates:
    - images/train and images/val directories
    - labels/train and labels/val directories
    - data.yaml configuration file
    """
    dataset = get_dataset(dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found"
        )
    
    try:
        train_count, val_count, path = build_dataset_from_approved_images(
            dataset_id,
            val_split=request.val_split,
            shuffle=request.shuffle
        )
        
        return {
            "message": "Dataset built successfully",
            "dataset_id": dataset_id,
            "train_images": train_count,
            "val_images": val_count,
            "path": str(path),
            "status": "ready"
        }
        
    except Exception as e:
        logger.exception(f"Failed to build dataset: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to build dataset: {str(e)}"
        )


@router.post(
    "/auto-build",
    summary="Auto-create and build dataset from approved images (Admin only)"
)
async def auto_build_dataset(
    name: str = Body(..., embed=True),
    tenant_id: str = Body("default", embed=True),
    project_id: str = Body("default", embed=True),
    val_split: float = Body(0.2, embed=True),
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Automatically create and build a dataset from all approved images.
    
    This is a convenience endpoint that:
    1. Creates a new dataset
    2. Adds all approved images
    3. Builds the YOLO-compatible structure
    """
    try:
        dataset_id, train_count, val_count = auto_build_dataset_from_approved(
            name=name,
            tenant_id=tenant_id,
            project_id=project_id,
            val_split=val_split,
            created_by=current_user["id"]
        )
        
        dataset = get_dataset(dataset_id)
        
        return {
            "message": "Dataset created and built successfully",
            "dataset": dataset,
            "train_images": train_count,
            "val_images": val_count
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.exception(f"Failed to auto-build dataset: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create dataset: {str(e)}"
        )


# ============================================================
# TRAINED MODEL ENDPOINTS
# ============================================================

@router.post(
    "/models",
    response_model=TrainedModelResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new model configuration (Admin only)"
)
async def create_model(
    data: TrainedModelCreate,
    current_user: dict = Depends(require_admin)
):
    """
    Create a new trained model configuration.
    
    This doesn't start training - it creates the model record
    that can then be trained with the /train endpoint.
    """
    try:
        model = create_trained_model(
            name=data.name,
            dataset_id=data.dataset_id,
            model_type=data.model_type,
            epochs=data.epochs,
            batch_size=data.batch_size,
            image_size=data.image_size,
            created_by=current_user["id"]
        )
        
        logger.info(f"Model created: {model['id']} by {current_user['username']}")
        
        return model
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get(
    "/models",
    summary="List all trained models"
)
async def list_models(
    dataset_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """List all trained models with optional dataset filtering."""
    models = get_all_trained_models(dataset_id=dataset_id)
    active = get_active_model()
    
    return {
        "models": models,
        "count": len(models),
        "active_model_id": active["id"] if active else None
    }


@router.get(
    "/models/{model_id}",
    summary="Get model details"
)
async def get_model_details(
    model_id: str,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get detailed information about a trained model."""
    model = get_trained_model(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model {model_id} not found"
        )
    return model


@router.post(
    "/models/{model_id}/set-active",
    summary="Set a model as the active model (Admin only)"
)
async def set_model_active(
    model_id: str,
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Set a trained model as the active model.
    
    The active model is used for AI-assisted annotation.
    Only one model can be active at a time.
    """
    model = get_trained_model(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model {model_id} not found"
        )
    
    if model["status"] != TrainingStatus.COMPLETED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only completed models can be set as active"
        )
    
    success = set_active_model(model_id)
    
    return {
        "message": "Model set as active",
        "model_id": model_id,
        "model_name": model["name"],
        "model_version": model["version"]
    }


# ============================================================
# TRAINING ENDPOINTS
# ============================================================

@router.post(
    "/models/{model_id}/train",
    summary="Start training a model (Admin only)"
)
async def start_model_training(
    model_id: str,
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Start training a model.
    
    Training is performed asynchronously in a background worker.
    Use the /training/status endpoint to monitor progress.
    
    **Prerequisites:**
    - Dataset must be in 'ready' status
    - Dataset must meet minimum samples threshold
    - No other training job can be in progress
    """
    model = get_trained_model(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model {model_id} not found"
        )
    
    try:
        job = start_training(model_id, model["dataset_id"])
        
        return {
            "message": "Training job queued",
            "job": job
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get(
    "/training/status",
    summary="Get training status"
)
async def get_training_status_endpoint(
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get the current training status and pending jobs."""
    return get_training_status()


@router.get(
    "/training/jobs/{job_id}",
    summary="Get training job details"
)
async def get_training_job_details(
    job_id: str,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get detailed information about a training job."""
    job = get_training_job(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Training job {job_id} not found"
        )
    return job


# ============================================================
# DATASET IMPORT ENDPOINTS
# ============================================================

@router.post(
    "/import",
    summary="Import an external dataset (Admin only)"
)
async def import_external_dataset(
    dataset_file: Annotated[UploadFile, File(description="ZIP file containing dataset")],
    import_config: Annotated[str, Form(description="JSON import configuration")],
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Import an external dataset (COCO JSON or YOLO format).
    
    The uploaded ZIP file should contain:
    - For COCO: annotations JSON file + images folder
    - For YOLO: images folder + labels folder
    
    Class mapping allows converting source class names to target classes.
    """
    try:
        config = json.loads(import_config)
        request = DatasetImportRequest(**config)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid import configuration: {str(e)}"
        )
    
    if request.source_format not in ["coco", "yolo"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source format must be 'coco' or 'yolo'"
        )
    
    # Save uploaded file
    import tempfile
    import zipfile
    from pathlib import Path
    
    try:
        # Create temp directory for extraction
        temp_dir = Path(tempfile.mkdtemp())
        zip_path = temp_dir / "dataset.zip"
        
        # Save uploaded file
        content = await dataset_file.read()
        zip_path.write_bytes(content)
        
        # Extract
        extract_dir = temp_dir / "extracted"
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_dir)
        
        # Create import record
        import_record = create_dataset_import(
            source_format=request.source_format,
            source_path=str(extract_dir),
            class_mapping=request.class_mapping,
            imported_by=current_user["id"]
        )
        
        # Process import based on format
        if request.source_format == "coco":
            result = await _import_coco_dataset(
                extract_dir,
                request.target_dataset_name,
                request.class_mapping,
                import_record["id"],
                current_user["id"]
            )
        else:
            result = await _import_yolo_dataset(
                extract_dir,
                request.target_dataset_name,
                request.class_mapping,
                import_record["id"],
                current_user["id"]
            )
        
        return result
        
    except Exception as e:
        logger.exception(f"Dataset import failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Import failed: {str(e)}"
        )


async def _import_coco_dataset(
    source_dir,
    dataset_name: str,
    class_mapping: Optional[dict],
    import_id: str,
    user_id: str
) -> dict:
    """Import a COCO format dataset."""
    from pathlib import Path
    import json as json_lib
    
    # Find annotations file
    annotations_files = list(source_dir.rglob("*.json"))
    if not annotations_files:
        update_dataset_import(import_id, status="failed", errors=["No COCO annotations file found"])
        raise ValueError("No COCO annotations JSON file found")
    
    annotations_file = annotations_files[0]
    
    with open(annotations_file, 'r') as f:
        coco_data = json_lib.load(f)
    
    # Extract categories
    categories = {cat['id']: cat['name'] for cat in coco_data.get('categories', [])}
    
    # Create dataset
    dataset = create_dataset(
        name=dataset_name,
        description=f"Imported from COCO format",
        created_by=user_id
    )
    
    # Process images and annotations
    imported_images = 0
    imported_annotations = 0
    errors = []
    
    image_id_map = {img['id']: img for img in coco_data.get('images', [])}
    
    # Group annotations by image
    annotations_by_image = {}
    for ann in coco_data.get('annotations', []):
        img_id = ann['image_id']
        if img_id not in annotations_by_image:
            annotations_by_image[img_id] = []
        annotations_by_image[img_id].append(ann)
    
    # Find images directory
    images_dir = source_dir / "images"
    if not images_dir.exists():
        # Try to find any image files
        image_files = list(source_dir.rglob("*.jpg")) + list(source_dir.rglob("*.png"))
        if image_files:
            images_dir = image_files[0].parent
    
    for img_id, img_info in image_id_map.items():
        try:
            # Find image file
            img_filename = img_info['file_name']
            img_path = images_dir / img_filename
            
            if not img_path.exists():
                errors.append(f"Image not found: {img_filename}")
                continue
            
            # Create annotated image record
            from ..core.visual_dataset_db import create_annotated_image, add_bounding_box
            
            image_record = create_annotated_image(
                original_filename=img_filename,
                stored_filename=img_filename,
                image_path=str(img_path),
                image_width=img_info['width'],
                image_height=img_info['height'],
                submitted_by=user_id
            )
            
            # Add bounding boxes
            if img_id in annotations_by_image:
                for ann in annotations_by_image[img_id]:
                    # Convert COCO bbox to YOLO format
                    x, y, w, h = ann['bbox']
                    x_center = (x + w/2) / img_info['width']
                    y_center = (y + h/2) / img_info['height']
                    width = w / img_info['width']
                    height = h / img_info['height']
                    
                    # Map class
                    source_class = categories.get(ann['category_id'], 'unknown')
                    target_class = source_class
                    if class_mapping and source_class in class_mapping:
                        target_class = class_mapping[source_class]
                    
                    # Find visual object class ID
                    from ..core.visual_dataset_db import get_all_visual_object_classes
                    all_classes = get_all_visual_object_classes()
                    class_id_map = {c['name']: c['id'] for c in all_classes}
                    
                    visual_class_id = class_id_map.get(target_class)
                    if not visual_class_id:
                        errors.append(f"Unknown class: {target_class}")
                        continue
                    
                    add_bounding_box(
                        image_id=image_record["id"],
                        visual_object_class_id=visual_class_id,
                        x_center=x_center,
                        y_center=y_center,
                        width=width,
                        height=height
                    )
                    imported_annotations += 1
            
            # Add to dataset
            add_image_to_dataset(dataset["id"], image_record["id"])
            imported_images += 1
            
        except Exception as e:
            errors.append(f"Error processing image {img_id}: {str(e)}")
    
    # Update import record
    update_dataset_import(
        import_id,
        status="completed",
        target_dataset_id=dataset["id"],
        imported_images=imported_images,
        imported_annotations=imported_annotations,
        errors=errors,
        imported_at=datetime.utcnow().isoformat()
    )
    
    return {
        "message": "COCO dataset imported",
        "dataset_id": dataset["id"],
        "imported_images": imported_images,
        "imported_annotations": imported_annotations,
        "errors": errors[:10] if errors else []
    }


async def _import_yolo_dataset(
    source_dir,
    dataset_name: str,
    class_mapping: Optional[dict],
    import_id: str,
    user_id: str
) -> dict:
    """Import a YOLO format dataset."""
    from pathlib import Path
    
    # Find images and labels directories
    images_dir = source_dir / "images"
    labels_dir = source_dir / "labels"
    
    if not images_dir.exists():
        images_dir = source_dir / "train" / "images"
        labels_dir = source_dir / "train" / "labels"
    
    if not images_dir.exists():
        update_dataset_import(import_id, status="failed", errors=["Images directory not found"])
        raise ValueError("Images directory not found in YOLO dataset")
    
    # Find data.yaml for class names
    data_yaml = source_dir / "data.yaml"
    class_names = []
    
    if data_yaml.exists():
        import yaml
        with open(data_yaml, 'r') as f:
            yaml_data = yaml.safe_load(f)
            names = yaml_data.get('names', [])
            if isinstance(names, dict):
                class_names = list(names.values())
            else:
                class_names = names
    
    # Create dataset
    dataset = create_dataset(
        name=dataset_name,
        description=f"Imported from YOLO format",
        created_by=user_id
    )
    
    # Process images
    imported_images = 0
    imported_annotations = 0
    errors = []
    
    from ..core.visual_dataset_db import create_annotated_image, add_bounding_box, get_all_visual_object_classes
    from PIL import Image
    
    all_classes = get_all_visual_object_classes()
    class_id_map = {c['name']: c['id'] for c in all_classes}
    
    image_extensions = ['.jpg', '.jpeg', '.png', '.bmp']
    
    for img_path in images_dir.iterdir():
        if img_path.suffix.lower() not in image_extensions:
            continue
        
        try:
            # Get image dimensions
            with Image.open(img_path) as img:
                width, height = img.size
            
            # Create image record
            image_record = create_annotated_image(
                original_filename=img_path.name,
                stored_filename=img_path.name,
                image_path=str(img_path),
                image_width=width,
                image_height=height,
                submitted_by=user_id
            )
            
            # Find corresponding label file
            label_path = labels_dir / f"{img_path.stem}.txt"
            
            if label_path.exists():
                with open(label_path, 'r') as f:
                    for line in f:
                        parts = line.strip().split()
                        if len(parts) != 5:
                            continue
                        
                        class_idx = int(parts[0])
                        x_center = float(parts[1])
                        y_center = float(parts[2])
                        box_width = float(parts[3])
                        box_height = float(parts[4])
                        
                        # Map class
                        source_class = class_names[class_idx] if class_idx < len(class_names) else f"class_{class_idx}"
                        target_class = source_class
                        if class_mapping and source_class in class_mapping:
                            target_class = class_mapping[source_class]
                        
                        visual_class_id = class_id_map.get(target_class)
                        if not visual_class_id:
                            errors.append(f"Unknown class: {target_class}")
                            continue
                        
                        add_bounding_box(
                            image_id=image_record["id"],
                            visual_object_class_id=visual_class_id,
                            x_center=x_center,
                            y_center=y_center,
                            width=box_width,
                            height=box_height
                        )
                        imported_annotations += 1
            
            # Add to dataset
            add_image_to_dataset(dataset["id"], image_record["id"])
            imported_images += 1
            
        except Exception as e:
            errors.append(f"Error processing {img_path.name}: {str(e)}")
    
    # Update import record
    update_dataset_import(
        import_id,
        status="completed",
        target_dataset_id=dataset["id"],
        imported_images=imported_images,
        imported_annotations=imported_annotations,
        errors=errors,
        imported_at=datetime.utcnow().isoformat()
    )
    
    return {
        "message": "YOLO dataset imported",
        "dataset_id": dataset["id"],
        "imported_images": imported_images,
        "imported_annotations": imported_annotations,
        "errors": errors[:10] if errors else []
    }


# ============================================================
# AUGMENTATION CONFIG ENDPOINTS
# ============================================================

@router.get(
    "/augmentation/default",
    summary="Get default augmentation configuration"
)
async def get_default_augmentation(
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get the default data augmentation configuration."""
    config = get_default_augmentation_config()
    if not config:
        return {
            "message": "No default augmentation configuration found",
            "config": None
        }
    return config


@router.post(
    "/augmentation",
    summary="Create augmentation configuration (Admin only)"
)
async def create_augmentation(
    data: AugmentationConfigCreate,
    current_user: dict = Depends(require_admin)
) -> dict:
    """Create a new augmentation configuration."""
    config = create_augmentation_config(
        name=data.name,
        config=data.config,
        is_default=data.is_default
    )
    return config
