"""User management schemas."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from pydantic import EmailStr, Field, validator

from app.models.user import UserRole
from app.schemas.common import BaseEntitySchema, BaseSchema


class UserBase(BaseSchema):
    """Base user schema with common fields."""

    email: EmailStr = Field(..., description="User email address")
    username: str = Field(
        ..., min_length=3, max_length=50, description="Unique username"
    )
    full_name: str = Field(..., min_length=1, max_length=255, description="Full name")
    bio: Optional[str] = Field(None, max_length=1000, description="User bio")
    avatar_url: Optional[str] = Field(None, description="Avatar image URL")


class UserCreate(UserBase):
    """Schema for creating a new user."""

    password: str = Field(..., min_length=8, description="User password")
    role: UserRole = Field(default=UserRole.USER, description="User role")

    @validator("username")
    def validate_username(cls, v):
        """Validate username format."""
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError("Username can only contain letters, numbers, underscores, and hyphens")
        return v.lower()

    @validator("password")
    def validate_password(cls, v):
        """Validate password strength."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UserUpdate(BaseSchema):
    """Schema for updating user information."""

    email: Optional[EmailStr] = Field(None, description="User email address")
    username: Optional[str] = Field(
        None, min_length=3, max_length=50, description="Unique username"
    )
    full_name: Optional[str] = Field(
        None, min_length=1, max_length=255, description="Full name"
    )
    bio: Optional[str] = Field(None, max_length=1000, description="User bio")
    avatar_url: Optional[str] = Field(None, description="Avatar image URL")
    is_active: Optional[bool] = Field(None, description="User active status")
    is_verified: Optional[bool] = Field(None, description="User verification status")
    role: Optional[UserRole] = Field(None, description="User role")

    @validator("username")
    def validate_username(cls, v):
        """Validate username format."""
        if v is not None and not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError("Username can only contain letters, numbers, underscores, and hyphens")
        return v.lower() if v else v


class UserInDB(UserBase, BaseEntitySchema):
    """User schema as stored in database."""

    hashed_password: str = Field(..., description="Hashed password")
    is_active: bool = Field(..., description="User active status")
    is_verified: bool = Field(..., description="User verification status")
    role: UserRole = Field(..., description="User role")


class UserPublic(UserBase, BaseEntitySchema):
    """Public user schema (no sensitive information)."""

    is_active: bool = Field(..., description="User active status")
    is_verified: bool = Field(..., description="User verification status")
    role: UserRole = Field(..., description="User role")
    video_count: Optional[int] = Field(None, description="Number of videos uploaded")


class UserProfile(UserPublic):
    """Extended user profile schema."""

    total_views: Optional[int] = Field(None, description="Total video views")
    total_downloads: Optional[int] = Field(None, description="Total video downloads")
    featured_videos_count: Optional[int] = Field(None, description="Number of featured videos")
    last_login: Optional[str] = Field(None, description="Last login timestamp")


class UserStats(BaseSchema):
    """User statistics schema."""

    user_id: UUID = Field(..., description="User ID")
    video_count: int = Field(..., description="Total number of videos")
    total_views: int = Field(..., description="Total video views")
    total_downloads: int = Field(..., description="Total video downloads")
    total_file_size_mb: float = Field(..., description="Total file size in MB")
    featured_videos_count: int = Field(..., description="Number of featured videos")
    processing_jobs_count: int = Field(..., description="Number of processing jobs")
    active_upload_sessions: int = Field(..., description="Number of active upload sessions")


class UserList(BaseSchema):
    """User list item schema."""

    id: UUID = Field(..., description="User ID")
    email: str = Field(..., description="User email")
    username: str = Field(..., description="Username")
    full_name: str = Field(..., description="Full name")
    role: UserRole = Field(..., description="User role")
    is_active: bool = Field(..., description="User active status")
    is_verified: bool = Field(..., description="User verification status")
    video_count: int = Field(..., description="Number of videos")
    created_at: str = Field(..., description="Account creation date")


class UserSearch(BaseSchema):
    """User search parameters."""

    query: Optional[str] = Field(None, description="Search query")
    role: Optional[UserRole] = Field(None, description="Filter by role")
    is_active: Optional[bool] = Field(None, description="Filter by active status")
    is_verified: Optional[bool] = Field(None, description="Filter by verification status")
    created_after: Optional[str] = Field(None, description="Filter by creation date")
    created_before: Optional[str] = Field(None, description="Filter by creation date")


class AdminUserUpdate(UserUpdate):
    """Admin-only user update schema with additional fields."""

    is_active: Optional[bool] = Field(None, description="User active status")
    is_verified: Optional[bool] = Field(None, description="User verification status")
    role: Optional[UserRole] = Field(None, description="User role")
    force_password_reset: Optional[bool] = Field(
        None, description="Force user to reset password on next login"
    )
