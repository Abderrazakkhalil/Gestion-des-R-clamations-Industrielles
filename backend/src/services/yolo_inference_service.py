"""
YOLO Inference Service
Handles running inference with trained YOLO models for AI-assisted annotation.
"""

import io
import logging
from pathlib import Path
from typing import List, Dict, Optional, Any

from ..core.visual_dataset_db import (
    get_visual_objects_for_complaint,
    get_all_visual_object_classes,
)

logger = logging.getLogger(__name__)


async def run_yolo_inference(
    image_data: bytes,
    model_path: str,
    image_width: int,
    image_height: int,
    complaint_type: Optional[str] = None,
    confidence_threshold: float = 0.25
) -> List[Dict[str, Any]]:
    """
    Run YOLO inference on an image.
    
    Args:
        image_data: Raw image bytes
        model_path: Path to YOLO model weights (.pt file)
        image_width: Original image width
        image_height: Original image height
        complaint_type: Optional complaint type to filter classes
        confidence_threshold: Minimum confidence for predictions
        
    Returns:
        List of predicted bounding boxes with class info
    """
    try:
        from ultralytics import YOLO
        from PIL import Image
    except ImportError:
        logger.warning("ultralytics or PIL not installed")
        return []
    
    # Load model
    model_file = Path(model_path)
    if not model_file.exists():
        logger.error(f"Model not found: {model_path}")
        return []
    
    try:
        model = YOLO(str(model_file))
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        return []
    
    # Load image
    try:
        image = Image.open(io.BytesIO(image_data))
    except Exception as e:
        logger.error(f"Failed to load image: {e}")
        return []
    
    # Run inference
    try:
        results = model.predict(
            image,
            conf=confidence_threshold,
            verbose=False
        )
    except Exception as e:
        logger.error(f"Inference failed: {e}")
        return []
    
    if not results or len(results) == 0:
        return []
    
    result = results[0]
    
    # Get class names from model
    class_names = model.names
    
    # Get allowed classes for complaint type if specified
    allowed_classes = None
    if complaint_type:
        allowed_objects = get_visual_objects_for_complaint(complaint_type)
        if allowed_objects:
            allowed_classes = {obj['name'] for obj in allowed_objects}
    
    # Get all visual object classes for mapping
    all_object_classes = get_all_visual_object_classes(active_only=True)
    class_name_to_id = {obj['name']: obj['id'] for obj in all_object_classes}
    class_name_to_display = {obj['name']: obj['display_name'] for obj in all_object_classes}
    class_name_to_color = {obj['name']: obj['color'] for obj in all_object_classes}
    
    # Process detections
    suggestions = []
    
    if result.boxes is not None:
        for box in result.boxes:
            # Get class info
            class_id = int(box.cls[0])
            class_name = class_names.get(class_id, f"class_{class_id}")
            confidence = float(box.conf[0])
            
            # Filter by allowed classes
            if allowed_classes and class_name not in allowed_classes:
                continue
            
            # Get bounding box coordinates (xyxy format)
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            
            # Convert to YOLO format (normalized)
            x_center = ((x1 + x2) / 2) / image_width
            y_center = ((y1 + y2) / 2) / image_height
            width = (x2 - x1) / image_width
            height = (y2 - y1) / image_height
            
            # Look up visual object class ID
            visual_object_class_id = class_name_to_id.get(class_name)
            
            suggestion = {
                "visual_object_class_id": visual_object_class_id,
                "class_name": class_name,
                "display_name": class_name_to_display.get(class_name, class_name),
                "color": class_name_to_color.get(class_name, "#3B82F6"),
                "x_center": round(x_center, 6),
                "y_center": round(y_center, 6),
                "width": round(width, 6),
                "height": round(height, 6),
                "confidence": round(confidence, 4),
                "is_ai_generated": True
            }
            
            suggestions.append(suggestion)
    
    # Sort by confidence
    suggestions.sort(key=lambda x: x["confidence"], reverse=True)
    
    logger.info(f"YOLO inference: {len(suggestions)} objects detected")
    
    return suggestions


def check_model_available(model_path: str) -> bool:
    """Check if a YOLO model is available and loadable."""
    try:
        from ultralytics import YOLO
        
        model_file = Path(model_path)
        if not model_file.exists():
            return False
        
        # Try to load the model
        model = YOLO(str(model_file))
        return True
        
    except ImportError:
        logger.warning("ultralytics not installed")
        return False
    except Exception as e:
        logger.error(f"Failed to check model: {e}")
        return False


def get_model_classes(model_path: str) -> List[str]:
    """Get the class names from a trained YOLO model."""
    try:
        from ultralytics import YOLO
        
        model_file = Path(model_path)
        if not model_file.exists():
            return []
        
        model = YOLO(str(model_file))
        return list(model.names.values())
        
    except ImportError:
        return []
    except Exception as e:
        logger.error(f"Failed to get model classes: {e}")
        return []
