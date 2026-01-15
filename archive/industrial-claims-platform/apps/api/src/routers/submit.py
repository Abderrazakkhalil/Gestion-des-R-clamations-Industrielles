"""
Submit Router - Claim Submission Endpoint
Handles POST /submit for multipart form data with image and annotation.
"""

import json
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from ..schemas.submission import YoloAnnotation, SubmissionResponse
from ..services.storage_service import StorageService, get_storage_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/submit", tags=["Submission"])


@router.post(
    "",
    response_model=SubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a claim with image and YOLO annotation",
    description="""
    Submit a claim with:
    - An image file (multipart/form-data)
    - JSON data containing the YOLO annotation and metadata
    
    The image is saved to `/data_lake/raw_images/` and the YOLO 
    annotation is saved to `/data_lake/yolo_labels/`.
    
    Returns the submission ID and file paths for reference.
    """
)
async def submit_claim(
    image: Annotated[UploadFile, File(description="Image file of the damage")],
    json_data: Annotated[str, Form(description="JSON string with annotation data")],
    storage_service: Annotated[StorageService, Depends(get_storage_service)]
) -> SubmissionResponse:
    """
    Submit a claim with image and YOLO annotation.
    
    Uses async file I/O to avoid blocking the event loop.
    """
    # Validate image
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Please upload an image."
        )
    
    # Parse JSON data
    try:
        data = json.loads(json_data)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON data: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON data format."
        )
    
    # Extract and validate YOLO annotation
    try:
        yolo_data = data.get("yolo_annotation", data)
        annotation = YoloAnnotation(
            class_id=yolo_data["class_id"],
            x_center=yolo_data["x_center"],
            y_center=yolo_data["y_center"],
            width=yolo_data["width"],
            height=yolo_data["height"]
        )
    except (KeyError, TypeError, ValueError) as e:
        logger.error(f"Invalid annotation data: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid YOLO annotation format. Required: class_id, x_center, y_center, width, height"
        )
    
    # Read image data
    try:
        image_data = await image.read()
    except Exception as e:
        logger.error(f"Failed to read image: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read image file."
        )
    
    # Extract metadata for storage
    metadata = {
        "description": data.get("description", ""),
        "timestamp": data.get("timestamp", ""),
        "predicted_category": data.get("predicted_category"),
        "predicted_confidence": data.get("predicted_confidence"),
    }
    
    # Save to data lake
    try:
        submission_id, image_path, label_path = await storage_service.save_submission(
            image_data=image_data,
            original_filename=image.filename or "image.jpg",
            annotation=annotation,
            metadata=metadata
        )
    except Exception as e:
        logger.exception(f"Failed to save submission: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save submission. Please try again."
        )
    
    logger.info(f"Submission saved: {submission_id}")
    
    return SubmissionResponse(
        status="created",
        message="Claim submitted successfully",
        submission_id=submission_id,
        image_path=f"raw_images/{image_path.name}",
        label_path=f"yolo_labels/{label_path.name}"
    )
