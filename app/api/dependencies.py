"""API dependencies for authentication and authorization."""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User, UserRole
from app.services.auth import auth_service

# HTTP Bearer token scheme
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Get the current authenticated user."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    token = credentials.credentials
    token_data = auth_service.verify_token(token)
    
    if token_data is None:
        raise credentials_exception
    
    user = await auth_service.get_user_by_id(db, token_data.user_id)
    if user is None:
        raise credentials_exception
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Get the current authenticated and active user."""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user


async def get_current_verified_user(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """Get the current authenticated, active, and verified user."""
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email not verified"
        )
    return current_user


async def get_current_admin_user(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """Get the current authenticated admin user."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user


async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """Get the current user if authenticated, otherwise None."""
    if credentials is None:
        return None
    
    token = credentials.credentials
    token_data = auth_service.verify_token(token)
    
    if token_data is None:
        return None
    
    user = await auth_service.get_user_by_id(db, token_data.user_id)
    return user if user and user.is_active else None


class RequirePermissions:
    """Dependency class for checking user permissions."""
    
    def __init__(self, *required_roles: UserRole):
        self.required_roles = required_roles
    
    def __call__(self, current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role not in self.required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        return current_user


class RequireOwnershipOrAdmin:
    """Dependency class for checking resource ownership or admin privileges."""
    
    def __init__(self, resource_owner_field: str = "owner_id"):
        self.resource_owner_field = resource_owner_field
    
    def __call__(self, current_user: User = Depends(get_current_active_user)):
        def check_ownership(resource):
            """Check if user owns the resource or is admin."""
            if current_user.role == UserRole.ADMIN:
                return True
            
            owner_id = getattr(resource, self.resource_owner_field, None)
            return owner_id == current_user.id
        
        return check_ownership


# Common permission dependencies
require_admin = RequirePermissions(UserRole.ADMIN)
require_user_or_admin = RequirePermissions(UserRole.USER, UserRole.ADMIN)


def create_pagination_params(
    page: int = 1,
    size: int = 20,
    max_size: int = 100,
):
    """Create pagination parameters with validation."""
    if page < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Page must be greater than 0"
        )
    
    if size < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Size must be greater than 0"
        )
    
    if size > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Size must not exceed {max_size}"
        )
    
    skip = (page - 1) * size
    return {"skip": skip, "limit": size, "page": page, "size": size}


async def get_pagination_params(
    page: int = 1,
    size: int = 20,
) -> dict:
    """Get pagination parameters as dependency."""
    return create_pagination_params(page, size)
