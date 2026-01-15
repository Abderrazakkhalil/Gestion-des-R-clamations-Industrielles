"""
Dataset Generation Service
Generates YOLO-compatible datasets from approved annotations.
Handles dataset versioning, train/val splits, and data.yaml generation.
"""

import json
import logging
import shutil
import random
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from ..core.config import settings
from ..core.visual_dataset_db import (
    get_dataset,
    get_dataset_images,
    update_dataset_status,
    update_dataset_classes,
    get_training_ready_images,
    get_boxes_for_image,
    get_all_visual_object_classes,
    DatasetStatus,
)

logger = logging.getLogger(__name__)


# Base path for datasets
DATASETS_BASE_PATH = Path(settings.raw_images_full_path).parent.parent / "datasets"
DATASETS_BASE_PATH.mkdir(parents=True, exist_ok=True)


def get_dataset_path(tenant_id: str, project_id: str, dataset_id: str) -> Path:
    """Get the path for a dataset directory."""
    return DATASETS_BASE_PATH / tenant_id / project_id / dataset_id


def generate_data_yaml(
    dataset_path: Path,
    class_names: List[str],
    train_path: str = "images/train",
    val_path: str = "images/val"
) -> Path:
    """
    Generate data.yaml file for YOLO training.
    
    Args:
        dataset_path: Path to dataset directory
        class_names: List of class names in order
        train_path: Relative path to training images
        val_path: Relative path to validation images
        
    Returns:
        Path to generated data.yaml
    """
    yaml_content = f"""# YOLO Dataset Configuration
# Generated: {datetime.utcnow().isoformat()}

path: {dataset_path.as_posix()}
train: {train_path}
val: {val_path}

# Number of classes
nc: {len(class_names)}

# Class names
names:
"""
    
    for i, name in enumerate(class_names):
        yaml_content += f"  {i}: {name}\n"
    
    yaml_path = dataset_path / "data.yaml"
    yaml_path.write_text(yaml_content, encoding="utf-8")
    
    logger.info(f"Generated data.yaml at {yaml_path}")
    return yaml_path


def generate_yolo_label_file(
    boxes: List[dict],
    class_name_to_id: Dict[str, int]
) -> str:
    """
    Generate YOLO format label content from bounding boxes.
    
    Args:
        boxes: List of bounding box dictionaries
        class_name_to_id: Mapping of class names to YOLO class IDs
        
    Returns:
        YOLO format label content
    """
    lines = []
    
    for box in boxes:
        class_name = box.get("class_name")
        if class_name not in class_name_to_id:
            logger.warning(f"Unknown class: {class_name}, skipping box")
            continue
        
        class_id = class_name_to_id[class_name]
        x_center = box["x_center"]
        y_center = box["y_center"]
        width = box["width"]
        height = box["height"]
        
        lines.append(f"{class_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}")
    
    return "\n".join(lines)


def build_dataset_from_approved_images(
    dataset_id: str,
    val_split: float = 0.2,
    shuffle: bool = True
) -> Tuple[int, int, Path]:
    """
    Build a YOLO-compatible dataset from approved images.
    
    Args:
        dataset_id: ID of the dataset to build
        val_split: Fraction of images to use for validation (0-1)
        shuffle: Whether to shuffle images before splitting
        
    Returns:
        Tuple of (train_count, val_count, dataset_path)
    """
    dataset = get_dataset(dataset_id)
    if not dataset:
        raise ValueError(f"Dataset {dataset_id} not found")
    
    # Get all approved images in dataset
    images = get_dataset_images(dataset_id)
    if not images:
        raise ValueError(f"No images in dataset {dataset_id}")
    
    # Create dataset directory structure
    dataset_path = get_dataset_path(
        dataset["tenant_id"],
        dataset["project_id"],
        dataset_id
    )
    
    # Clean existing directory
    if dataset_path.exists():
        shutil.rmtree(dataset_path)
    
    # Create directories
    (dataset_path / "images" / "train").mkdir(parents=True, exist_ok=True)
    (dataset_path / "images" / "val").mkdir(parents=True, exist_ok=True)
    (dataset_path / "labels" / "train").mkdir(parents=True, exist_ok=True)
    (dataset_path / "labels" / "val").mkdir(parents=True, exist_ok=True)
    
    # Collect all unique classes used
    all_classes = set()
    image_data = []
    
    for img in images:
        boxes = get_boxes_for_image(img["id"])
        if boxes:
            for box in boxes:
                all_classes.add(box["class_name"])
            image_data.append({
                "image": img,
                "boxes": boxes
            })
    
    if not image_data:
        raise ValueError("No images with valid annotations found")
    
    # Create class mapping (sorted for consistency)
    class_names = sorted(list(all_classes))
    class_name_to_id = {name: i for i, name in enumerate(class_names)}
    
    logger.info(f"Dataset classes: {class_names}")
    
    # Shuffle and split
    if shuffle:
        random.shuffle(image_data)
    
    split_idx = int(len(image_data) * (1 - val_split))
    train_data = image_data[:split_idx]
    val_data = image_data[split_idx:]
    
    # Process training images
    train_count = 0
    for item in train_data:
        success = _copy_image_and_label(
            item["image"],
            item["boxes"],
            dataset_path / "images" / "train",
            dataset_path / "labels" / "train",
            class_name_to_id
        )
        if success:
            train_count += 1
    
    # Process validation images
    val_count = 0
    for item in val_data:
        success = _copy_image_and_label(
            item["image"],
            item["boxes"],
            dataset_path / "images" / "val",
            dataset_path / "labels" / "val",
            class_name_to_id
        )
        if success:
            val_count += 1
    
    # Generate data.yaml
    data_yaml_path = generate_data_yaml(dataset_path, class_names)
    
    # Update dataset record
    class_info = [{"id": i, "name": name} for i, name in enumerate(class_names)]
    update_dataset_classes(dataset_id, class_info)
    update_dataset_status(dataset_id, DatasetStatus.READY)
    
    logger.info(f"Dataset {dataset_id} built: {train_count} train, {val_count} val images")
    
    return train_count, val_count, dataset_path


def _copy_image_and_label(
    image: dict,
    boxes: List[dict],
    images_dir: Path,
    labels_dir: Path,
    class_name_to_id: Dict[str, int]
) -> bool:
    """
    Copy image and create label file.
    
    Returns:
        True if successful
    """
    try:
        source_path = Path(image["image_path"])
        
        if not source_path.exists():
            logger.warning(f"Image not found: {source_path}")
            return False
        
        # Copy image
        stem = source_path.stem
        dest_image = images_dir / source_path.name
        shutil.copy2(source_path, dest_image)
        
        # Generate label
        label_content = generate_yolo_label_file(boxes, class_name_to_id)
        label_path = labels_dir / f"{stem}.txt"
        label_path.write_text(label_content, encoding="utf-8")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to copy image/label: {e}")
        return False


def auto_build_dataset_from_approved(
    name: str,
    tenant_id: str = "default",
    project_id: str = "default",
    val_split: float = 0.2,
    created_by: str = None
) -> Tuple[str, int, int]:
    """
    Automatically create and build a dataset from all approved images.
    
    Args:
        name: Name for the new dataset
        tenant_id: Tenant identifier
        project_id: Project identifier
        val_split: Validation split fraction
        created_by: User ID who created the dataset
        
    Returns:
        Tuple of (dataset_id, train_count, val_count)
    """
    from ..core.visual_dataset_db import create_dataset, add_image_to_dataset
    
    # Get all approved images
    approved_images = get_training_ready_images(tenant_id, project_id)
    
    if not approved_images:
        raise ValueError("No approved images available for dataset creation")
    
    # Create dataset
    dataset = create_dataset(
        name=name,
        description=f"Auto-generated from {len(approved_images)} approved images",
        tenant_id=tenant_id,
        project_id=project_id,
        created_by=created_by
    )
    
    # Add all approved images
    for img in approved_images:
        # Determine split
        split = "val" if random.random() < val_split else "train"
        add_image_to_dataset(dataset["id"], img["id"], split=split)
    
    # Build the dataset
    train_count, val_count, _ = build_dataset_from_approved_images(dataset["id"])
    
    return dataset["id"], train_count, val_count


def get_dataset_info(dataset_id: str) -> Optional[dict]:
    """Get detailed information about a dataset including file paths."""
    dataset = get_dataset(dataset_id)
    if not dataset:
        return None
    
    dataset_path = get_dataset_path(
        dataset["tenant_id"],
        dataset["project_id"],
        dataset_id
    )
    
    info = dict(dataset)
    info["path"] = str(dataset_path)
    info["exists"] = dataset_path.exists()
    
    if dataset_path.exists():
        # Count files
        train_images = list((dataset_path / "images" / "train").glob("*")) if (dataset_path / "images" / "train").exists() else []
        val_images = list((dataset_path / "images" / "val").glob("*")) if (dataset_path / "images" / "val").exists() else []
        
        info["train_images"] = len(train_images)
        info["val_images"] = len(val_images)
        info["data_yaml_exists"] = (dataset_path / "data.yaml").exists()
    
    return info
