"""
Annotation Submission Router - API endpoints for submitting visual annotations.
Handles the complainant-side annotation workflow for visual proof images.
"""

import json
import logging
import uuid
import aiofiles
from datetime import datetime
from pathlib import Path
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel, Field

from ..core.config import settings
from ..core.security import get_current_user
from ..core.visual_dataset_db import (
    create_annotated_image,
    add_bounding_box,
    get_annotated_image_with_boxes,
    get_visual_objects_for_complaint,
    get_all_visual_object_classes,
    get_active_model,
    AnnotationStatus,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/annotate", tags=["Annotation Submission"])


# ============================================================
# SCHEMAS
# ============================================================

class BoundingBoxInput(BaseModel):
    """Schema for a single bounding box annotation."""
    visual_object_class_id: str = Field(..., description="ID of the visual object class")
    x_center: float = Field(..., ge=0, le=1, description="X center (normalized 0-1)")
    y_center: float = Field(..., ge=0, le=1, description="Y center (normalized 0-1)")
    width: float = Field(..., gt=0, le=1, description="Width (normalized 0-1)")
    height: float = Field(..., gt=0, le=1, description="Height (normalized 0-1)")
    confidence: Optional[float] = Field(None, ge=0, le=1, description="AI confidence if AI-generated")
    is_ai_generated: bool = Field(False, description="Whether this was AI-suggested")


class AnnotationSubmission(BaseModel):
    """Schema for submitting an annotated image."""
    claim_id: Optional[str] = Field(None, description="Associated claim ID if any")
    complaint_type: Optional[str] = Field(None, description="Type of complaint for context")
    bounding_boxes: List[BoundingBoxInput] = Field(..., min_length=1, description="List of bounding boxes")
    image_width: int = Field(..., gt=0, description="Original image width in pixels")
    image_height: int = Field(..., gt=0, description="Original image height in pixels")
    tenant_id: str = Field("default", description="Tenant identifier")
    project_id: str = Field("default", description="Project identifier")


class AnnotationResponse(BaseModel):
    """Response after submitting an annotation."""
    image_id: str
    status: str
    message: str
    bounding_boxes_count: int
    image_path: str


class AIAssistanceRequest(BaseModel):
    """Request for AI-assisted annotation."""
    complaint_type: Optional[str] = None
    image_width: int
    image_height: int


class AIAssistanceResponse(BaseModel):
    """Response with AI-suggested annotations."""
    model_used: Optional[str]
    maturity_level: int
    suggested_boxes: List[dict]
    message: str


# ============================================================
# ANNOTATION SUBMISSION ENDPOINT
# ============================================================

@router.post(
    "/submit",
    response_model=AnnotationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit an annotated visual proof image"
)
async def submit_annotation(
    image: Annotated[UploadFile, File(description="Visual proof image file")],
    annotation_data: Annotated[str, Form(description="JSON string with annotation data")],
    current_user: dict = Depends(get_current_user)
):
    """
    Submit a visual proof image with bounding box annotations.
    
    This endpoint is used during claim submission to attach annotated images
    as visual evidence. The annotations mark concrete visual objects
    (not abstract complaint categories).
    
    **Workflow:**
    1. User uploads an image as visual proof
    2. User draws bounding boxes around relevant objects
    3. For each box, user selects the appropriate visual object class
    4. Submission is stored with status "unverified"
    5. Admin reviews and approves before data can be used for training
    
    **Important:** Only visual proof images should go through this endpoint.
    Documents (PDFs, scans) should NOT be processed here.
    """
    # Validate image type
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Only images are allowed for visual annotation."
        )
    
    # Parse annotation data
    try:
        data = json.loads(annotation_data)
        submission = AnnotationSubmission(**data)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in annotation_data: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON format in annotation_data"
        )
    except Exception as e:
        logger.error(f"Invalid annotation data: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid annotation data: {str(e)}"
        )
    
    # Validate at least one bounding box
    if not submission.bounding_boxes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one bounding box annotation is required"
        )
    
    # Validate bounding box classes against allowed classes for complaint type
    if submission.complaint_type:
        allowed_objects = get_visual_objects_for_complaint(submission.complaint_type)
        allowed_ids = {obj['id'] for obj in allowed_objects}
        
        for box in submission.bounding_boxes:
            if allowed_ids and box.visual_object_class_id not in allowed_ids:
                # Log warning but allow - admin will validate
                logger.warning(
                    f"Visual object {box.visual_object_class_id} not in allowed list "
                    f"for complaint type {submission.complaint_type}"
                )
    
    # Read image data
    try:
        image_data = await image.read()
    except Exception as e:
        logger.error(f"Failed to read image: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read image file"
        )
    
    # Generate storage paths
    original_filename = image.filename or "image.jpg"
    ext = Path(original_filename).suffix.lower() or ".jpg"
    stored_filename = f"visual_{uuid.uuid4().hex[:12]}{ext}"
    
    # Store image in visual annotations directory
    visual_images_dir = settings.raw_images_full_path.parent / "visual_annotations"
    visual_images_dir.mkdir(parents=True, exist_ok=True)
    
    image_path = visual_images_dir / stored_filename
    
    try:
        async with aiofiles.open(image_path, "wb") as f:
            await f.write(image_data)
    except Exception as e:
        logger.error(f"Failed to save image: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save image file"
        )
    
    # Determine maturity level
    ai_boxes = [b for b in submission.bounding_boxes if b.is_ai_generated]
    maturity_level = 0
    if ai_boxes:
        maturity_level = 1  # AI-assisted
    
    # Create annotated image record
    try:
        image_record = create_annotated_image(
            original_filename=original_filename,
            stored_filename=stored_filename,
            image_path=str(image_path),
            image_width=submission.image_width,
            image_height=submission.image_height,
            submitted_by=current_user["id"],
            claim_id=submission.claim_id,
            complaint_type=submission.complaint_type,
            tenant_id=submission.tenant_id,
            project_id=submission.project_id,
            maturity_level=maturity_level
        )
        
        # Add bounding boxes
        for box in submission.bounding_boxes:
            add_bounding_box(
                image_id=image_record["id"],
                visual_object_class_id=box.visual_object_class_id,
                x_center=box.x_center,
                y_center=box.y_center,
                width=box.width,
                height=box.height,
                confidence=box.confidence,
                is_ai_generated=box.is_ai_generated
            )
        
        logger.info(
            f"Annotation submitted: {image_record['id']} with "
            f"{len(submission.bounding_boxes)} boxes by {current_user['username']}"
        )
        
        return AnnotationResponse(
            image_id=image_record["id"],
            status="unverified",
            message="Annotation submitted successfully. Pending admin review.",
            bounding_boxes_count=len(submission.bounding_boxes),
            image_path=f"visual_annotations/{stored_filename}"
        )
        
    except Exception as e:
        logger.exception(f"Failed to create annotation record: {e}")
        # Clean up saved image
        try:
            image_path.unlink()
        except:
            pass
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save annotation data"
        )


@router.get(
    "/allowed-objects/{complaint_type}",
    summary="Get allowed visual objects for a complaint type"
)
async def get_allowed_objects(
    complaint_type: str,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """
    Get the list of visual object classes allowed for a specific complaint type.
    
    This is used by the annotation interface to constrain the label choices
    when the user draws bounding boxes.
    """
    allowed = get_visual_objects_for_complaint(complaint_type)
    
    if not allowed:
        # Return all classes if no specific mapping exists
        all_classes = get_all_visual_object_classes(active_only=True)
        return {
            "complaint_type": complaint_type,
            "has_specific_mapping": False,
            "allowed_objects": all_classes,
            "message": "No specific mapping found. All visual objects are allowed."
        }
    
    return {
        "complaint_type": complaint_type,
        "has_specific_mapping": True,
        "allowed_objects": allowed
    }


@router.get(
    "/my-submissions",
    summary="Get current user's annotation submissions"
)
async def get_my_submissions(
    limit: int = 50,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get the current user's annotation submissions."""
    from ..core.visual_dataset_db import get_visual_db_connection
    
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM annotated_images
        WHERE submitted_by = ?
        ORDER BY submitted_at DESC
        LIMIT ?
    """, (current_user["id"], limit))
    
    images = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    # Enrich with bounding box counts
    for img in images:
        full_img = get_annotated_image_with_boxes(img["id"])
        if full_img:
            img["bounding_boxes_count"] = len(full_img.get("bounding_boxes", []))
    
    return {
        "submissions": images,
        "count": len(images)
    }


# ============================================================
# AI-ASSISTED ANNOTATION ENDPOINTS
# ============================================================

@router.post(
    "/ai-assist",
    response_model=AIAssistanceResponse,
    summary="Get AI-suggested bounding boxes for an image"
)
async def get_ai_suggestions(
    image: Annotated[UploadFile, File(description="Image to analyze")],
    request_data: Annotated[str, Form(description="JSON with request parameters")],
    current_user: dict = Depends(get_current_user)
):
    """
    Get AI-suggested bounding boxes for an image.
    
    This endpoint uses a trained YOLO model to suggest bounding boxes
    for the uploaded image. The user can then confirm, adjust, or reject
    these suggestions.
    
    **Maturity Levels:**
    - Level 0: Manual - No AI assistance (this endpoint not used)
    - Level 1: AI-Assisted - AI proposes boxes, user confirms/adjusts
    - Level 2: Semi-Automatic - AI predicts with high confidence
    
    Requires an active trained model to be available.
    """
    # Parse request data
    try:
        data = json.loads(request_data)
        request = AIAssistanceRequest(**data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid request data: {str(e)}"
        )
    
    # Check for active model
    active_model = get_active_model()
    
    if not active_model:
        return AIAssistanceResponse(
            model_used=None,
            maturity_level=0,
            suggested_boxes=[],
            message="No trained model available. Manual annotation required."
        )
    
    # Check if model weights exist
    if not active_model.get("weights_path") or not Path(active_model["weights_path"]).exists():
        return AIAssistanceResponse(
            model_used=active_model.get("name"),
            maturity_level=0,
            suggested_boxes=[],
            message="Model weights not found. Manual annotation required."
        )
    
    # Read image
    try:
        image_data = await image.read()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read image"
        )
    
    # Run inference with YOLO model
    try:
        from ..services.yolo_inference_service import run_yolo_inference
        
        suggestions = await run_yolo_inference(
            image_data=image_data,
            model_path=active_model["weights_path"],
            image_width=request.image_width,
            image_height=request.image_height,
            complaint_type=request.complaint_type
        )
        
        maturity_level = 1 if suggestions else 0
        
        # Check for high-confidence predictions (Level 2)
        high_confidence_count = sum(1 for s in suggestions if s.get("confidence", 0) > 0.8)
        if high_confidence_count > 0 and high_confidence_count == len(suggestions):
            maturity_level = 2
        
        return AIAssistanceResponse(
            model_used=f"{active_model['name']} {active_model['version']}",
            maturity_level=maturity_level,
            suggested_boxes=suggestions,
            message=f"Found {len(suggestions)} objects" if suggestions else "No objects detected"
        )
        
    except ImportError:
        logger.warning("YOLO inference service not available")
        return AIAssistanceResponse(
            model_used=None,
            maturity_level=0,
            suggested_boxes=[],
            message="YOLO inference service not available"
        )
    except Exception as e:
        logger.error(f"AI inference failed: {e}")
        return AIAssistanceResponse(
            model_used=active_model.get("name"),
            maturity_level=0,
            suggested_boxes=[],
            message=f"AI inference failed: {str(e)}"
        )


@router.get(
    "/maturity-status",
    summary="Get current AI assistance maturity status"
)
async def get_maturity_status(
    current_user: dict = Depends(get_current_user)
) -> dict:
    """
    Get the current maturity level of AI-assisted annotation.
    
    **Levels:**
    - Level 0: Manual annotation only (no trained model)
    - Level 1: AI-assisted (model suggests, user confirms)
    - Level 2: Semi-automatic (high-confidence predictions)
    """
    active_model = get_active_model()
    
    if not active_model:
        return {
            "maturity_level": 0,
            "level_name": "Manual",
            "description": "No trained model available. All annotations are manual.",
            "active_model": None
        }
    
    # Check model quality from metrics
    metrics = active_model.get("metrics", {})
    map50 = metrics.get("mAP50", 0)
    
    if map50 >= 0.7:
        maturity_level = 2
        level_name = "Semi-Automatic"
        description = "High-quality model available. AI can make confident predictions."
    elif map50 >= 0.3:
        maturity_level = 1
        level_name = "AI-Assisted"
        description = "Model available for suggestions. User review recommended."
    else:
        maturity_level = 0
        level_name = "Manual"
        description = "Model quality too low for reliable suggestions."
    
    return {
        "maturity_level": maturity_level,
        "level_name": level_name,
        "description": description,
        "active_model": {
            "id": active_model["id"],
            "name": active_model["name"],
            "version": active_model["version"],
            "metrics": metrics
        }
    }
