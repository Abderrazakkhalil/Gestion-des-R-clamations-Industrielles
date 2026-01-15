"""
SLA Router - SLA Management and Monitoring Endpoints
Provides endpoints for SLA statistics, high-risk monitoring, task tracking, and SLA operations.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
import logging

from ..core.security import get_current_user
from ..core.database import (
    get_sla_by_claim_id,
    get_claims_with_high_sla_risk,
    get_sla_statistics,
    get_task_progress,
    get_claim_progress_summary,
    update_task_status,
    get_operator_workload,
    UserRole
)

router = APIRouter(prefix="/sla", tags=["SLA Management"])
logger = logging.getLogger(__name__)


# ============================================================
# SCHEMAS
# ============================================================

class SLAResponse(BaseModel):
    """Response schema for SLA data."""
    claim_id: str
    criticality: str
    sla_delay_hours: int
    justification: str
    operator_profile: str
    todo_list: list
    sla_risk: str
    generated_at: str
    model_used: Optional[str]
    sla_deadline: str


class TaskStatusUpdate(BaseModel):
    """Schema for updating task status."""
    status: str  # pending, in_progress, completed, blocked
    notes: Optional[str] = None


# ============================================================
# ENDPOINTS
# ============================================================

@router.get("/statistics")
async def get_sla_stats(current_user: dict = Depends(get_current_user)):
    """
    Get SLA statistics for the dashboard.
    
    Returns:
        - Total SLA decisions
        - Breakdown by criticality
        - Breakdown by risk level
        - Average SLA hours by category
    """
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs et opérateurs"
        )
    
    stats = get_sla_statistics()
    return stats


@router.get("/high-risk")
async def get_high_risk_claims(current_user: dict = Depends(get_current_user)):
    """
    Get all claims with HIGH SLA breach risk.
    
    Returns claims that:
    - Have SLA risk marked as 'High'
    - Are not yet resolved or rejected
    - Ordered by deadline (most urgent first)
    """
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs et opérateurs"
        )
    
    high_risk_claims = get_claims_with_high_sla_risk()
    
    # Log warning if there are high-risk claims
    if high_risk_claims:
        logger.warning(f"⚠️ {len(high_risk_claims)} claims with HIGH SLA breach risk!")
    
    return {
        "count": len(high_risk_claims),
        "claims": high_risk_claims
    }


@router.get("/config")
async def get_sla_config(current_user: dict = Depends(get_current_user)):
    """
    Get current SLA AI service configuration.
    Admin only.
    """
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs"
        )
    
    from ..services.sla_ai_service import sla_config
    
    return {
        "enabled": sla_config.enabled,
        "model_name": sla_config.model_name,
        "temperature": sla_config.temperature,
        "max_tokens": sla_config.max_tokens,
        "default_sla_hours": sla_config.default_sla_hours,
        "high_risk_threshold_hours": sla_config.high_risk_threshold_hours,
        "medium_risk_threshold_hours": sla_config.medium_risk_threshold_hours,
        "max_retries": sla_config.max_retries
    }


@router.get("/health")
async def sla_health_check():
    """
    Health check for the SLA AI service.
    Tests connectivity to Groq API.
    """
    try:
        from ..services.sla_ai_service import get_sla_service
        
        service = get_sla_service()
        
        return {
            "status": "healthy",
            "enabled": service.config.enabled,
            "model": service.config.model_name,
            "provider": "Groq"
        }
    except Exception as e:
        logger.error(f"SLA service health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


# ============================================================
# TASK PROGRESS TRACKING ENDPOINTS
# ============================================================

@router.get("/claims/{claim_id}/tasks")
async def get_claim_tasks(
    claim_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get all tasks and their progress for a specific claim.
    
    Returns:
        - List of tasks with status
        - Progress summary (percentage completed, etc.)
    """
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux opérateurs et administrateurs"
        )
    
    # Get SLA decision for todo list
    sla = get_sla_by_claim_id(claim_id)
    if not sla:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="SLA non trouvé pour cette réclamation"
        )
    
    # Get task progress
    tasks = get_task_progress(claim_id)
    summary = get_claim_progress_summary(claim_id)
    
    # Merge SLA todo_list with progress
    import json
    todo_list = json.loads(sla.get("todo_list", "[]")) if isinstance(sla.get("todo_list"), str) else sla.get("todo_list", [])
    
    # Enrich tasks with original todo info
    tasks_with_details = []
    for i, todo in enumerate(todo_list):
        task_progress = next(
            (t for t in tasks if t["step_number"] == todo.get("step_number", i + 1)),
            None
        )
        tasks_with_details.append({
            "step_number": todo.get("step_number", i + 1),
            "task": todo.get("task", ""),
            "deadline_minutes": todo.get("deadline_minutes", 30),
            "priority": todo.get("priority", i + 1),
            "verification": todo.get("verification", ""),
            "dependencies": todo.get("dependencies", []),
            "status": task_progress["status"] if task_progress else "pending",
            "completed_at": task_progress["completed_at"] if task_progress else None,
            "completed_by_name": task_progress.get("completed_by_name") if task_progress else None,
            "notes": task_progress["notes"] if task_progress else None
        })
    
    return {
        "claim_id": claim_id,
        "tasks": tasks_with_details,
        "progress": summary,
        "sla_deadline": sla.get("sla_deadline"),
        "criticality": sla.get("criticality")
    }


@router.put("/claims/{claim_id}/tasks/{step_number}")
async def update_task(
    claim_id: str,
    step_number: int,
    update: TaskStatusUpdate,
    current_user: dict = Depends(get_current_user)
):
    """
    Update the status of a specific task.
    
    Allowed statuses:
    - pending: Not started
    - in_progress: Currently being worked on
    - completed: Done
    - blocked: Cannot proceed (add notes for reason)
    """
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux opérateurs et administrateurs"
        )
    
    valid_statuses = ["pending", "in_progress", "completed", "blocked"]
    if update.status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Statut invalide. Valeurs acceptées: {valid_statuses}"
        )
    
    success = update_task_status(
        claim_id=claim_id,
        step_number=step_number,
        status=update.status,
        operator_id=current_user["id"],
        notes=update.notes
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la mise à jour du statut de la tâche"
        )
    
    # Get updated progress
    summary = get_claim_progress_summary(claim_id)
    
    logger.info(f"Task {step_number} for claim {claim_id} updated to {update.status} by {current_user['username']}")
    
    return {
        "success": True,
        "message": f"Tâche {step_number} mise à jour: {update.status}",
        "progress": summary
    }


@router.get("/workload")
async def get_workload_stats(current_user: dict = Depends(get_current_user)):
    """
    Get workload statistics for operators.
    
    Admin: See all operators
    Operator: See only their own stats
    """
    if current_user["role"] == UserRole.ADMIN.value:
        workload = get_operator_workload()
    elif current_user["role"] == UserRole.OPERATOR.value:
        workload = get_operator_workload(current_user["id"])
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux opérateurs et administrateurs"
        )
    
    return {
        "operators": workload
    }
