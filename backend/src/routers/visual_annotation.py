"""
Visual Annotation Router - API endpoints for visual dataset management.
Handles visual object classes, complaint mappings, annotations, and validation.
"""

import json
import logging
from typing import Annotated, List, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from pydantic import BaseModel, Field

from ..core.security import get_current_user, require_admin
from ..core.visual_dataset_db import (
    # Visual Object Classes
    create_visual_object_class,
    get_visual_object_class,
    get_all_visual_object_classes,
    update_visual_object_class,
    delete_visual_object_class,
    # Complaint Mappings
    get_visual_objects_for_complaint,
    get_all_complaint_mappings,
    set_complaint_visual_mappings,
    # Annotations
    get_validation_queue,
    get_annotated_image_with_boxes,
    update_image_status,
    get_images_by_status,
    get_training_ready_images,
    # Stats
    get_visual_dataset_stats,
    AnnotationStatus,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/visual", tags=["Visual Annotation"])


# ============================================================
# SCHEMAS
# ============================================================

class VisualObjectClassCreate(BaseModel):
    """Schema for creating a visual object class."""
    name: str = Field(..., min_length=1, max_length=50, description="Unique identifier name (snake_case)")
    display_name: str = Field(..., min_length=1, max_length=100, description="Human-readable display name")
    description: Optional[str] = Field(None, max_length=500)
    color: str = Field("#3B82F6", pattern=r"^#[0-9A-Fa-f]{6}$")


class VisualObjectClassUpdate(BaseModel):
    """Schema for updating a visual object class."""
    display_name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    color: Optional[str] = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    is_active: Optional[bool] = None


class VisualObjectClassResponse(BaseModel):
    """Response schema for visual object class."""
    id: str
    name: str
    display_name: str
    description: Optional[str]
    color: str
    is_active: bool
    created_at: str
    updated_at: str


class ComplaintMappingUpdate(BaseModel):
    """Schema for updating complaint type to visual object mappings."""
    complaint_type: str
    visual_object_class_ids: List[str]


class ImageReviewRequest(BaseModel):
    """Schema for reviewing an annotated image."""
    status: str = Field(..., description="New status: approved, corrected, or rejected")
    review_notes: Optional[str] = Field(None, max_length=1000)


class ValidationQueueResponse(BaseModel):
    """Response schema for validation queue."""
    images: List[dict]
    total: int
    pending: int


# ============================================================
# VISUAL OBJECT CLASS ENDPOINTS (ADMIN)
# ============================================================

@router.get(
    "/object-classes",
    response_model=List[VisualObjectClassResponse],
    summary="Get all visual object classes"
)
async def list_visual_object_classes(
    active_only: bool = Query(True, description="Filter to active classes only"),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all visual object classes.
    These are the concrete visual objects that can be detected by YOLO.
    """
    classes = get_all_visual_object_classes(active_only=active_only)
    return classes


@router.post(
    "/object-classes",
    response_model=VisualObjectClassResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a visual object class (Admin only)"
)
async def create_object_class(
    data: VisualObjectClassCreate,
    current_user: dict = Depends(require_admin)
):
    """
    Create a new visual object class.
    
    Visual object classes represent concrete, detectable objects (e.g., "pipe_leak", "broken_cable").
    These should NOT be abstract business concepts like complaint categories.
    """
    try:
        result = create_visual_object_class(
            name=data.name,
            display_name=data.display_name,
            description=data.description,
            color=data.color
        )
        logger.info(f"Created visual object class: {data.name}")
        return result
    except Exception as e:
        logger.error(f"Failed to create visual object class: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create class: {str(e)}"
        )


@router.get(
    "/object-classes/{class_id}",
    response_model=VisualObjectClassResponse,
    summary="Get a visual object class by ID"
)
async def get_object_class(
    class_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific visual object class."""
    result = get_visual_object_class(class_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Visual object class {class_id} not found"
        )
    return result


@router.patch(
    "/object-classes/{class_id}",
    response_model=VisualObjectClassResponse,
    summary="Update a visual object class (Admin only)"
)
async def update_object_class(
    class_id: str,
    data: VisualObjectClassUpdate,
    current_user: dict = Depends(require_admin)
):
    """Update a visual object class."""
    result = update_visual_object_class(
        class_id,
        **data.model_dump(exclude_unset=True)
    )
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Visual object class {class_id} not found"
        )
    return result


@router.delete(
    "/object-classes/{class_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a visual object class (Admin only)"
)
async def remove_object_class(
    class_id: str,
    current_user: dict = Depends(require_admin)
):
    """Soft delete a visual object class (sets is_active = false)."""
    success = delete_visual_object_class(class_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Visual object class {class_id} not found"
        )


# ============================================================
# COMPLAINT TYPE MAPPING ENDPOINTS (ADMIN)
# ============================================================

@router.get(
    "/mappings",
    summary="Get all complaint type to visual object mappings"
)
async def list_complaint_mappings(
    current_user: dict = Depends(get_current_user)
) -> dict:
    """
    Get all mappings between complaint types and allowed visual object classes.
    
    This defines which visual objects are valid for each complaint category.
    For example, "Maintenance" complaints might allow detecting "pipe_leak", "broken_cable", etc.
    """
    mappings = get_all_complaint_mappings()
    return {
        "mappings": mappings,
        "complaint_types": list(mappings.keys())
    }


@router.get(
    "/mappings/{complaint_type}",
    summary="Get visual objects allowed for a complaint type"
)
async def get_complaint_mapping(
    complaint_type: str,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get the visual object classes allowed for a specific complaint type."""
    objects = get_visual_objects_for_complaint(complaint_type)
    return {
        "complaint_type": complaint_type,
        "allowed_visual_objects": objects
    }


@router.put(
    "/mappings/{complaint_type}",
    summary="Set visual object mappings for a complaint type (Admin only)"
)
async def update_complaint_mapping(
    complaint_type: str,
    visual_object_class_ids: List[str] = Body(...),
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Set the allowed visual object classes for a complaint type.
    This replaces all existing mappings for this complaint type.
    """
    success = set_complaint_visual_mappings(complaint_type, visual_object_class_ids)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update mappings"
        )
    
    # Return updated mapping
    objects = get_visual_objects_for_complaint(complaint_type)
    return {
        "complaint_type": complaint_type,
        "allowed_visual_objects": objects,
        "message": f"Updated {len(visual_object_class_ids)} mappings"
    }


# ============================================================
# VALIDATION QUEUE ENDPOINTS (ADMIN)
# ============================================================

@router.get(
    "/validation-queue",
    summary="Get images pending validation (Admin only)"
)
async def get_validation_queue_endpoint(
    limit: int = Query(50, ge=1, le=200),
    tenant_id: Optional[str] = None,
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Get the queue of annotated images pending admin validation.
    
    Images in the queue have status = "unverified" and need to be
    approved, corrected, or rejected before they can be used for training.
    """
    images = get_validation_queue(tenant_id=tenant_id, limit=limit)
    
    # Get counts
    from ..core.visual_dataset_db import get_images_by_status
    pending_images = get_images_by_status(AnnotationStatus.UNVERIFIED, tenant_id=tenant_id, limit=10000)
    
    return {
        "images": images,
        "count": len(images),
        "total_pending": len(pending_images)
    }


@router.get(
    "/images/{image_id}",
    summary="Get an annotated image with its bounding boxes"
)
async def get_image_details(
    image_id: str,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get detailed information about an annotated image including all bounding boxes."""
    image = get_annotated_image_with_boxes(image_id)
    if not image:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Image {image_id} not found"
        )
    return image


@router.post(
    "/images/{image_id}/review",
    summary="Review an annotated image (Admin only)"
)
async def review_image(
    image_id: str,
    review: ImageReviewRequest,
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Review an annotated image and update its status.
    
    Possible actions:
    - **approved**: Image and annotations are correct, ready for training
    - **corrected**: Admin has made corrections, now ready for training
    - **rejected**: Image or annotations are unusable, will not be used for training
    """
    # Validate status
    try:
        new_status = AnnotationStatus(review.status)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Must be one of: approved, corrected, rejected"
        )
    
    # Cannot set back to unverified
    if new_status == AnnotationStatus.UNVERIFIED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot set status back to unverified"
        )
    
    result = update_image_status(
        image_id=image_id,
        status=new_status,
        reviewed_by=current_user["id"],
        review_notes=review.review_notes
    )
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Image {image_id} not found"
        )
    
    logger.info(f"Image {image_id} reviewed as {new_status.value} by {current_user['username']}")
    
    return {
        "message": f"Image {review.status}",
        "image_id": image_id,
        "status": result["status"],
        "reviewed_by": current_user["username"],
        "reviewed_at": result["reviewed_at"]
    }


@router.get(
    "/images",
    summary="List annotated images with filtering"
)
async def list_images(
    status_filter: Optional[str] = Query(None, alias="status"),
    tenant_id: Optional[str] = None,
    project_id: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_user)
) -> dict:
    """List annotated images with optional status filtering."""
    if status_filter:
        try:
            annotation_status = AnnotationStatus(status_filter)
            images = get_images_by_status(
                annotation_status,
                tenant_id=tenant_id,
                project_id=project_id,
                limit=limit,
                offset=offset
            )
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: unverified, approved, corrected, rejected"
            )
    else:
        # Get all images
        from ..core.visual_dataset_db import get_visual_db_connection
        conn = get_visual_db_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM annotated_images WHERE 1=1"
        params = []
        
        if tenant_id:
            query += " AND tenant_id = ?"
            params.append(tenant_id)
        if project_id:
            query += " AND project_id = ?"
            params.append(project_id)
        
        query += " ORDER BY submitted_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        images = [dict(row) for row in cursor.fetchall()]
        conn.close()
    
    return {
        "images": images,
        "count": len(images),
        "limit": limit,
        "offset": offset
    }


@router.get(
    "/training-ready",
    summary="Get images ready for training"
)
async def get_training_ready(
    tenant_id: str = "default",
    project_id: str = "default",
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get all images that have been approved and are ready for training."""
    images = get_training_ready_images(tenant_id=tenant_id, project_id=project_id)
    return {
        "images": images,
        "count": len(images),
        "tenant_id": tenant_id,
        "project_id": project_id
    }


# ============================================================
# STATISTICS ENDPOINTS
# ============================================================

@router.get(
    "/stats",
    summary="Get visual dataset statistics"
)
async def get_stats(
    tenant_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get comprehensive statistics for visual datasets."""
    stats = get_visual_dataset_stats(tenant_id=tenant_id)
    return stats
