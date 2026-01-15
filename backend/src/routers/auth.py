"""
Authentication Router - Login, Token Management, User Info
"""

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from ..core.security import (
    create_access_token, 
    get_current_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from ..core.database import (
    authenticate_user, 
    get_all_users,
    UserRole
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ============================================================
# SCHEMAS
# ============================================================

class LoginRequest(BaseModel):
    """Login request payload."""
    username: str
    password: str


class TokenResponse(BaseModel):
    """Token response after successful login."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int = ACCESS_TOKEN_EXPIRE_MINUTES * 60  # seconds
    user: dict


class UserResponse(BaseModel):
    """User information response."""
    id: str
    username: str
    email: str
    full_name: str
    role: str
    service: Optional[str] = None


# ============================================================
# ENDPOINTS
# ============================================================

@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    """
    Authenticate user and return JWT token.
    
    Test credentials:
    - Admin: admin / admin123
    - Réclamateur: reclamateur / reclamateur123
    - Operators: op_maintenance, op_qualite, op_it, op_logistique, op_sav, op_hse, op_classification / operator123
    """
    user = authenticate_user(request.username, request.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiants incorrects",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token = create_access_token(
        data={
            "sub": user["username"],
            "role": user["role"],
            "user_id": user["id"],
            "service": user.get("service")
        },
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    # Remove sensitive data from user response
    user_response = {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "full_name": user["full_name"],
        "role": user["role"],
        "service": user.get("service")
    }
    
    return TokenResponse(
        access_token=access_token,
        user=user_response
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current authenticated user information."""
    return UserResponse(
        id=current_user["id"],
        username=current_user["username"],
        email=current_user["email"],
        full_name=current_user["full_name"],
        role=current_user["role"],
        service=current_user.get("service")
    )


@router.get("/users")
async def list_users(current_user: dict = Depends(get_current_user)):
    """List all users (admin only)."""
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs"
        )
    
    users = get_all_users()
    # Remove password hashes from response
    return [
        {
            "id": u["id"],
            "username": u["username"],
            "email": u["email"],
            "full_name": u["full_name"],
            "role": u["role"],
            "service": u.get("service"),
            "is_active": u["is_active"]
        }
        for u in users
    ]


@router.post("/logout")
async def logout():
    """
    Logout endpoint (client-side token removal).
    JWT is stateless, so this is just for API completeness.
    """
    return {"message": "Déconnexion réussie"}
