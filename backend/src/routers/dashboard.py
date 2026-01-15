"""
Dashboard Router - Admin Statistics & Monitoring
Provides comprehensive analytics for the admin dashboard.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from ..core.security import get_current_user
from ..core.database import (
    get_dashboard_stats,
    get_operator_stats,
    get_operator_stats_with_sla,
    get_all_claims,
    get_claims_by_service,
    reset_database_claims_only,
    reset_database_full,
    UserRole,
    ServiceType
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


# ============================================================
# SCHEMAS
# ============================================================

class StatusBreakdown(BaseModel):
    """Status breakdown for claims."""
    pending: int
    in_progress: int
    resolved: int
    rejected: int


class PerformanceMetrics(BaseModel):
    """Performance metrics for claims resolution."""
    avg_resolution_time_hours: float
    resolution_rate_percent: float
    total_resolved: int


class DashboardResponse(BaseModel):
    """Complete dashboard statistics response."""
    total_claims: int
    status_breakdown: StatusBreakdown
    claims_by_service: dict
    performance_metrics: PerformanceMetrics
    recent_claims: list


class OperatorDashboardResponse(BaseModel):
    """Operator-specific dashboard response."""
    total_assigned: int
    pending: int
    in_progress: int
    resolved: int
    critical_pending: int = 0
    claims: list


# ============================================================
# ADMIN ENDPOINTS
# ============================================================

@router.get("/admin", response_model=DashboardResponse)
async def get_admin_dashboard(current_user: dict = Depends(get_current_user)):
    """
    Get comprehensive admin dashboard with all statistics.
    
    Includes:
    - Total claims count
    - Status breakdown (pending, in progress, resolved, rejected)
    - Claims per service
    - Performance metrics (avg resolution time, resolution rate)
    - Recent claims
    """
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs"
        )
    
    stats = get_dashboard_stats()
    return DashboardResponse(**stats)


@router.get("/operator", response_model=OperatorDashboardResponse)
async def get_operator_dashboard(current_user: dict = Depends(get_current_user)):
    """
    Get operator-specific dashboard with assigned claims and SLA information.
    
    Claims are sorted by:
    1. Criticality (Critical > High > Medium > Low)
    2. SLA Risk (High > Medium > Low)
    3. Deadline (earliest first)
    
    Each claim includes:
    - SLA criticality and risk level
    - Deadline for resolution
    - Todo list with task priorities
    - Operator profile recommendation
    """
    if current_user["role"] not in [UserRole.OPERATOR.value, UserRole.ADMIN.value]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux opérateurs"
        )
    
    stats = get_operator_stats_with_sla(current_user["id"])
    return OperatorDashboardResponse(**stats)


@router.get("/service/{service_name}")
async def get_service_claims(
    service_name: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get claims for a specific service.
    Operators can only see their own service.
    Admins can see all services.
    """
    # Validate service name
    try:
        service = ServiceType(service_name)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Service invalide: {service_name}"
        )
    
    # Check access rights
    if current_user["role"] == UserRole.OPERATOR.value:
        if current_user.get("service") != service_name:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous n'avez accès qu'aux réclamations de votre service"
            )
    elif current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès non autorisé"
        )
    
    claims = get_claims_by_service(service)
    return {
        "service": service_name,
        "total": len(claims),
        "claims": claims
    }


@router.get("/all-claims")
async def get_all_claims_list(current_user: dict = Depends(get_current_user)):
    """
    Get all claims (admin only).
    """
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs"
        )
    
    claims = get_all_claims()
    return {
        "total": len(claims),
        "claims": claims
    }


# ============================================================
# DATABASE RESET ENDPOINTS (ADMIN ONLY)
# ============================================================

class ResetResponse(BaseModel):
    """Response for database reset operations."""
    claims_deleted: int
    sla_decisions_deleted: int
    task_progress_deleted: int
    users_deleted: int = 0
    default_users_created: bool = False
    status: str


@router.post("/admin/reset-claims", response_model=ResetResponse)
async def reset_claims_data(current_user: dict = Depends(get_current_user)):
    """
    Reset all claims, SLA decisions, and task progress.
    
    ⚠️ WARNING: This will permanently delete all complaint data!
    Users will be preserved.
    
    Only accessible by administrators.
    """
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs"
        )
    
    result = reset_database_claims_only()
    return ResetResponse(**result)


@router.post("/admin/reset-full", response_model=ResetResponse)
async def reset_full_database(current_user: dict = Depends(get_current_user)):
    """
    Full database reset including users.
    
    ⚠️ WARNING: This will permanently delete ALL data!
    Default users will be recreated after reset.
    
    Only accessible by administrators.
    """
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs"
        )
    
    result = reset_database_full()
    return ResetResponse(**result)
