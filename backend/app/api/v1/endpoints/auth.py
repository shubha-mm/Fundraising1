from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional
import logging

from app.core.database import get_supabase
from app.core.security import verify_password, get_password_hash, create_access_token, verify_token
from app.core.config import settings
from app.core.auth import get_current_user
from app.models.user import User, UserCreate, UserLogin, UserResponse, UserProfile, UserRole
from app.services.user_service import UserService
from app.core.exceptions import AuthenticationException, ValidationException
from app.core.error_handler import handle_validation_error, handle_attribute_error, create_safe_user_response

router = APIRouter()
security = HTTPBearer()
logger = logging.getLogger(__name__)




@router.post("/register", response_model=UserResponse)
async def register(user_data: UserCreate):
    """Register a new user"""
    try:
        supabase = get_supabase()
        user_service = UserService(supabase)
        
        # Check if user already exists
        existing_user = await user_service.get_user_by_email(user_data.email)
        if existing_user:
            raise ValidationException("User with this email already exists")
        
        # Enforce allowed roles (only student or donor via public register)
        requested_role = getattr(user_data, "role", None)
        if requested_role:
            role_str = requested_role.value if isinstance(requested_role, UserRole) else str(requested_role).lower()
            if role_str not in ("student", "donor"):
                raise ValidationException("Invalid role for public registration")

        # Create new user
        user = await user_service.create_user(user_data)
        return UserResponse(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            role=user.role,
            status=user.status,
            is_verified=user.is_verified,
            created_at=user.created_at
        )
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/login")
async def login(login_data: UserLogin):
    """Login user and return access token"""
    try:
        supabase = get_supabase()
        user_service = UserService(supabase)
        
        # If admin credentials are configured, allow admin-only login via saved creds
        if settings.ADMIN_EMAIL and settings.ADMIN_PASSWORD_HASH and login_data.email.lower() == settings.ADMIN_EMAIL.lower():
            # Verify password against stored admin hash
            if not verify_password(login_data.password, settings.ADMIN_PASSWORD_HASH):
                raise AuthenticationException("Invalid email or password")
            # Build a minimal admin user response (ID -1 indicates config admin)
            access_token = create_access_token(data={"sub": "-1"})
            return {
                "access_token": access_token,
                "token_type": "bearer",
                "user": {
                    "id": -1,
                    "email": settings.ADMIN_EMAIL,
                    "first_name": "Admin",
                    "last_name": "User",
                    "role": "admin",
                    "status": "active",
                    "is_verified": True,
                    "created_at": "1970-01-01T00:00:00Z"
                }
            }
        
        # Get user by email (internal model for password verification)
        user_internal = await user_service.get_user_internal_by_email(login_data.email)
        if not user_internal:
            raise AuthenticationException("Invalid email or password")
        
        # Verify password
        if not user_internal.password_hash or not verify_password(login_data.password, user_internal.password_hash):
            raise AuthenticationException("Invalid email or password")
        
        # Convert to public user for response
        user = user_internal.to_public_user()
        
        # Create access token
        access_token = create_access_token(data={"sub": str(user.id)})
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": create_safe_user_response(user)
        }
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=401, detail=str(e))


@router.get("/me", response_model=UserProfile)
async def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """Get current user profile"""
    try:
        supabase = get_supabase()
        user_service = UserService(supabase)
        
        profile = await user_service.get_user_profile(current_user.id)
        return profile
    except Exception as e:
        logger.error(f"Get profile error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/verify-email")
async def verify_email(token: str):
    """Verify user email with token"""
    try:
        supabase = get_supabase()
        user_service = UserService(supabase)
        
        result = await user_service.verify_email(token)
        return {"message": "Email verified successfully"}
    except Exception as e:
        logger.error(f"Email verification error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/forgot-password")
async def forgot_password(email: str):
    """Send password reset email"""
    try:
        supabase = get_supabase()
        user_service = UserService(supabase)
        
        result = await user_service.send_password_reset(email)
        return {"message": "Password reset email sent"}
    except Exception as e:
        logger.error(f"Forgot password error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/reset-password")
async def reset_password(token: str, new_password: str):
    """Reset password with token"""
    try:
        supabase = get_supabase()
        user_service = UserService(supabase)
        
        result = await user_service.reset_password(token, new_password)
        return {"message": "Password reset successfully"}
    except Exception as e:
        logger.error(f"Password reset error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
