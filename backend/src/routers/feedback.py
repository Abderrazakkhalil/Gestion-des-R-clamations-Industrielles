"""
Feedback Loop Router - API endpoints for feedback management and model improvement.
Handles operator corrections, re-routing, and training triggers.
"""

import logging
import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Body, Query
from pydantic import BaseModel, Field

from ..core.security import get_current_user, require_admin, require_operator_or_admin
from ..services.feedback_loop import (
    get_feedback_service,
    get_model_registry,
    get_fine_tuning_pipeline,
    FeedbackService,
)
from ..services.feedback_loop.feedback_service import FeedbackEntry, FeedbackStatus
from ..services.feedback_loop.model_registry import ModelStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/feedback", tags=["Feedback Loop"])


# ============================================================
# SCHEMAS
# ============================================================

class FeedbackSubmission(BaseModel):
    """Schema for submitting a classification correction."""
    complaint_id: Optional[str] = Field(None, description="ID of the misclassified complaint (alias: claim_id)")
    claim_id: Optional[str] = Field(None, description="ID of the misclassified claim (alias: complaint_id)")
    original_text: str = Field(..., min_length=10, description="Original complaint text")
    predicted_label: str = Field(..., description="Label predicted by the model")
    corrected_label: str = Field(..., description="Correct label as determined by operator")
    notes: Optional[str] = Field(None, max_length=500, description="Optional correction notes")
    
    @property
    def resolved_complaint_id(self) -> str:
        """Get the complaint ID (supports both field names)."""
        return self.complaint_id or self.claim_id or ""
    notes: Optional[str] = Field(None, max_length=500, description="Optional correction notes")


class FeedbackResponse(BaseModel):
    """Response after submitting feedback."""
    success: bool
    message: str
    feedback_id: Optional[str] = None
    rerouted: bool = False
    new_service: Optional[str] = None


class TrainingTriggerRequest(BaseModel):
    """Request to manually trigger training."""
    auto_deploy: bool = Field(True, description="Auto-deploy if improvement detected")
    config_overrides: Optional[dict] = Field(None, description="Training config overrides")


class ModelSwapRequest(BaseModel):
    """Request to swap model versions."""
    to_version: str = Field(..., description="Version ID to swap to")
    reason: Optional[str] = Field(None, description="Reason for swap")


# ============================================================
# OPERATOR ENDPOINTS - Feedback Submission
# ============================================================

@router.post(
    "/submit",
    response_model=FeedbackResponse,
    summary="Submit classification correction (Operator)"
)
async def submit_feedback(
    feedback: FeedbackSubmission,
    current_user: dict = Depends(require_operator_or_admin)
) -> FeedbackResponse:
    """
    Submit a classification correction for a misclassified complaint.
    
    This will:
    1. Record the feedback for future model training
    2. Immediately re-route the complaint to the correct service
    3. Notify the target service
    """
    feedback_service = get_feedback_service()
    model_registry = get_model_registry()
    
    # Resolve complaint_id from either field
    complaint_id = feedback.resolved_complaint_id
    if not complaint_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either complaint_id or claim_id is required"
        )
    
    # Get current model version
    active_version = model_registry.get_active_version()
    model_version = active_version["version_id"] if active_version else "v1.0"
    
    # Create feedback entry
    feedback_id = f"fb_{uuid.uuid4().hex[:12]}"
    entry = FeedbackEntry(
        id=feedback_id,
        complaint_id=complaint_id,
        original_text=feedback.original_text,
        predicted_label=feedback.predicted_label,
        corrected_label=feedback.corrected_label,
        operator_id=current_user["id"],
        operator_name=current_user.get("full_name", current_user["username"]),
        timestamp=datetime.utcnow().isoformat(),
        model_version=model_version,
        confidence_score=0.0,  # Could be passed from frontend
        notes=feedback.notes
    )
    
    # Add feedback
    success, message = feedback_service.add_feedback(entry)
    
    if not success:
        return FeedbackResponse(
            success=False,
            message=message,
            feedback_id=None,
            rerouted=False
        )
    
    # Re-route the complaint immediately
    rerouted, new_service = await _reroute_complaint(
        complaint_id,
        feedback.corrected_label,
        current_user
    )
    
    return FeedbackResponse(
        success=True,
        message="Feedback recorded and complaint re-routed" if rerouted else "Feedback recorded",
        feedback_id=feedback_id,
        rerouted=rerouted,
        new_service=new_service
    )


async def _reroute_complaint(
    complaint_id: str,
    correct_service: str,
    current_user: dict
) -> tuple:
    """Re-route a complaint to the correct service."""
    try:
        from ..core.database import get_db
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Update the complaint's category (service)
            # Note: assigned_operator_id would need to be updated based on the new service
            cursor.execute("""
                UPDATE claims 
                SET predicted_category = ?,
                    status = 'pending',
                    updated_at = ?
                WHERE id = ?
            """, (
                correct_service,
                datetime.utcnow().isoformat(),
                complaint_id
            ))
            
            if cursor.rowcount > 0:
                conn.commit()
                logger.info(f"Complaint {complaint_id} re-routed to {correct_service}")
                return True, correct_service
            else:
                logger.warning(f"Complaint {complaint_id} not found for re-routing")
                return False, None
                
    except Exception as e:
        logger.exception(f"Failed to re-route complaint: {e}")
        return False, None


@router.get(
    "/my-feedback",
    summary="Get feedback submitted by current operator"
)
async def get_my_feedback(
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(require_operator_or_admin)
) -> dict:
    """Get all feedback entries submitted by the current operator."""
    feedback_service = get_feedback_service()
    
    # This would need a method in feedback_service to filter by operator
    # For now, we return all pending feedback
    pending = feedback_service.get_pending_feedback(limit=limit)
    
    # Filter by operator
    my_feedback = [
        f for f in pending 
        if f.get("operator_id") == current_user["id"]
    ]
    
    return {
        "feedback": my_feedback,
        "count": len(my_feedback)
    }


@router.get(
    "/complaint/{complaint_id}",
    summary="Get feedback history for a complaint"
)
async def get_complaint_feedback(
    complaint_id: str,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get all feedback entries for a specific complaint."""
    feedback_service = get_feedback_service()
    feedback = feedback_service.get_feedback_for_complaint(complaint_id)
    
    return {
        "complaint_id": complaint_id,
        "feedback": feedback,
        "count": len(feedback)
    }


# ============================================================
# ADMIN ENDPOINTS - Monitoring & Control
# ============================================================

@router.get(
    "/stats",
    summary="Get feedback statistics (Admin)"
)
async def get_feedback_stats(
    current_user: dict = Depends(require_admin)
) -> dict:
    """Get comprehensive feedback statistics."""
    feedback_service = get_feedback_service()
    return feedback_service.get_statistics()


@router.get(
    "/pending",
    summary="Get pending feedback entries (Admin)"
)
async def get_pending_feedback(
    limit: int = Query(100, ge=1, le=1000),
    current_user: dict = Depends(require_admin)
) -> dict:
    """Get all pending feedback entries awaiting training."""
    feedback_service = get_feedback_service()
    pending = feedback_service.get_pending_feedback(limit=limit)
    
    return {
        "entries": pending,
        "count": len(pending),
        "threshold": feedback_service._trigger_threshold,
        "ready_for_training": len(pending) >= feedback_service._trigger_threshold
    }


@router.post(
    "/trigger-training",
    summary="Manually trigger model training (Admin)"
)
async def trigger_training(
    request: TrainingTriggerRequest = Body(...),
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Manually trigger the fine-tuning pipeline.
    
    This will:
    1. Collect all pending feedback
    2. Merge with historical training data
    3. Fine-tune the model
    4. Validate and compare performance
    5. Optionally deploy if improvement detected
    """
    feedback_service = get_feedback_service()
    pipeline = get_fine_tuning_pipeline()
    
    # Check if enough feedback
    pending_count = feedback_service.get_pending_count()
    
    if pending_count < 10:
        return {
            "success": False,
            "message": f"Not enough feedback for training. Need at least 10, have {pending_count}",
            "pending_count": pending_count
        }
    
    # Create batch and mark feedback as queued
    batch_id = f"batch_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    pending = feedback_service.get_pending_feedback()
    feedback_ids = [f["id"] for f in pending]
    feedback_service.mark_as_queued(feedback_ids, batch_id)
    
    # Start training
    success, message, run_id = pipeline.start_training(
        batch_id=batch_id,
        auto_deploy=request.auto_deploy,
        config_overrides=request.config_overrides
    )
    
    return {
        "success": success,
        "message": message,
        "run_id": run_id,
        "batch_id": batch_id,
        "feedback_count": len(feedback_ids)
    }


@router.get(
    "/training-status",
    summary="Get training pipeline status (Admin)"
)
async def get_training_status(
    current_user: dict = Depends(require_admin)
) -> dict:
    """Get the current status of the training pipeline."""
    pipeline = get_fine_tuning_pipeline()
    return pipeline.get_status()


@router.get(
    "/training-history",
    summary="Get training run history (Admin)"
)
async def get_training_history(
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(require_admin)
) -> dict:
    """Get history of training pipeline runs."""
    pipeline = get_fine_tuning_pipeline()
    history = pipeline.get_run_history(limit=limit)
    
    return {
        "runs": history,
        "count": len(history)
    }


@router.post(
    "/threshold",
    summary="Set training trigger threshold (Admin)"
)
async def set_threshold(
    threshold: int = Body(..., ge=10, le=1000, embed=True),
    current_user: dict = Depends(require_admin)
) -> dict:
    """Set the feedback count threshold for automatic training trigger."""
    feedback_service = get_feedback_service()
    feedback_service.set_trigger_threshold(threshold)
    
    return {
        "success": True,
        "new_threshold": threshold
    }


# ============================================================
# MODEL REGISTRY ENDPOINTS
# ============================================================

@router.get(
    "/models",
    summary="List model versions (Admin)"
)
async def list_models(
    status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(require_admin)
) -> dict:
    """List all registered model versions."""
    registry = get_model_registry()
    
    status_filter = ModelStatus(status) if status else None
    versions = registry.list_versions(status=status_filter, limit=limit)
    active = registry.get_active_version()
    
    return {
        "versions": versions,
        "count": len(versions),
        "active_version": active["version_id"] if active else None
    }


@router.get(
    "/models/active",
    summary="Get active model version"
)
async def get_active_model(
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get the currently active model version."""
    registry = get_model_registry()
    active = registry.get_active_version()
    
    if not active:
        return {"active": False, "version": None}
    
    return {
        "active": True,
        "version": active
    }


@router.post(
    "/models/swap",
    summary="Hot-swap model version (Admin)"
)
async def swap_model(
    request: ModelSwapRequest,
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Hot-swap to a different model version.
    
    This is a zero-downtime operation that immediately updates
    the model used for inference.
    """
    registry = get_model_registry()
    
    success, message = registry.hot_swap(
        to_version=request.to_version,
        swapped_by=current_user["username"],
        reason=request.reason
    )
    
    return {
        "success": success,
        "message": message
    }


@router.post(
    "/models/rollback",
    summary="Rollback to previous model version (Admin)"
)
async def rollback_model(
    reason: str = Body("Manual rollback", embed=True),
    current_user: dict = Depends(require_admin)
) -> dict:
    """
    Rollback to the previous model version.
    
    Use this if the current model is performing poorly.
    """
    registry = get_model_registry()
    
    success, message = registry.rollback(
        swapped_by=current_user["username"],
        reason=reason
    )
    
    return {
        "success": success,
        "message": message
    }


@router.get(
    "/models/swap-history",
    summary="Get model swap history (Admin)"
)
async def get_swap_history(
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(require_admin)
) -> dict:
    """Get the history of model swaps."""
    registry = get_model_registry()
    history = registry.get_swap_history(limit=limit)
    
    return {
        "history": history,
        "count": len(history)
    }


# ============================================================
# VALID LABELS ENDPOINT
# ============================================================

@router.get(
    "/labels",
    summary="Get valid service labels"
)
async def get_valid_labels(
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Get the list of valid service labels for corrections."""
    labels = [
        {"id": "Maintenance", "name": "Maintenance", "description": "Pannes machines, réparations"},
        {"id": "Qualité", "name": "Qualité", "description": "Défauts produits, non-conformités"},
        {"id": "IT", "name": "IT", "description": "Problèmes informatiques, logiciels"},
        {"id": "Logistique", "name": "Logistique", "description": "Livraisons, stocks, transport"},
        {"id": "SAV", "name": "SAV", "description": "Service après-vente, clients"},
        {"id": "HSE", "name": "HSE", "description": "Sécurité, environnement, accidents"},
        {"id": "Classification", "name": "Classification", "description": "Demandes de classification"},
    ]
    
    return {"labels": labels}


# ============================================================
# ADDITIONAL ADMIN ENDPOINTS FOR MONITORING UI
# ============================================================

@router.get(
    "/recent",
    summary="Get recent feedback entries (Admin)"
)
async def get_recent_feedback(
    limit: int = Query(10, ge=1, le=100),
    current_user: dict = Depends(require_admin)
) -> list:
    """Get the most recent feedback entries for the monitoring dashboard."""
    feedback_service = get_feedback_service()
    entries = feedback_service.get_recent_feedback(limit=limit)
    return entries


@router.get(
    "/models/registry",
    summary="Get model registry info (Admin)"
)
async def get_registry_info(
    current_user: dict = Depends(require_admin)
) -> dict:
    """Get comprehensive model registry information."""
    registry = get_model_registry()
    
    active = registry.get_active_version()
    versions = registry.list_versions(limit=20)
    
    return {
        "active_model": active,
        "total_versions": len(versions),
        "versions_history": versions
    }


@router.get(
    "/pipeline/status",
    summary="Get training pipeline status (Admin)"
)
async def get_pipeline_status(
    current_user: dict = Depends(require_admin)
) -> dict:
    """Get the current training pipeline status with recent runs."""
    pipeline = get_fine_tuning_pipeline()
    
    status = pipeline.get_status()
    history = pipeline.get_run_history(limit=10)
    
    return {
        "is_training": status.get("is_training", False),
        "current_run": status.get("current_run"),
        "recent_runs": history
    }

