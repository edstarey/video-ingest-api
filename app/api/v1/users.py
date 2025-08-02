"""User management endpoints."""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.dependencies import (
    get_current_active_user,
    get_current_admin_user,
    get_pagination_params,
)
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.video import Video
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.user import (
    UserCreate,
    UserList,
    UserProfile,
    UserPublic,
    UserStats,
    UserUpdate,
)
from app.services.auth import auth_service

router = APIRouter()


@router.get("/", response_model=PaginatedResponse[UserList])
async def list_users(
    pagination: dict = Depends(get_pagination_params),
    role: Optional[UserRole] = Query(None, description="Filter by user role"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    is_verified: Optional[bool] = Query(None, description="Filter by verification status"),
    search: Optional[str] = Query(None, description="Search by username, email, or full name"),
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """List all users (admin only)."""
    # Build query
    query = select(User).options(selectinload(User.videos))
    
    # Apply filters
    if role:
        query = query.where(User.role == role)
    if is_active is not None:
        query = query.where(User.is_active == is_active)
    if is_verified is not None:
        query = query.where(User.is_verified == is_verified)
    if search:
        search_term = f"%{search}%"
        query = query.where(
            (User.username.ilike(search_term)) |
            (User.email.ilike(search_term)) |
            (User.full_name.ilike(search_term))
        )
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Apply pagination
    query = query.offset(pagination["skip"]).limit(pagination["limit"])
    result = await db.execute(query)
    users = result.scalars().all()
    
    # Convert to response format
    user_list = []
    for user in users:
        user_list.append(UserList(
            id=user.id,
            email=user.email,
            username=user.username,
            full_name=user.full_name,
            role=user.role,
            is_active=user.is_active,
            is_verified=user.is_verified,
            video_count=len(user.videos),
            created_at=user.created_at.isoformat(),
        ))
    
    pages = (total + pagination["size"] - 1) // pagination["size"]
    
    return PaginatedResponse(
        items=user_list,
        total=total,
        page=pagination["page"],
        size=pagination["size"],
        pages=pages,
        has_next=pagination["page"] < pages,
        has_prev=pagination["page"] > 1,
    )


@router.post("/", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new user (admin only)."""
    # Check if email is already taken
    if await auth_service.is_email_taken(db, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if username is already taken
    if await auth_service.is_username_taken(db, user_data.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Create new user
    user = await auth_service.create_user(
        db=db,
        email=user_data.email,
        username=user_data.username,
        password=user_data.password,
        full_name=user_data.full_name,
        role=user_data.role,
        bio=user_data.bio,
        avatar_url=user_data.avatar_url,
    )
    
    return UserPublic(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        bio=user.bio,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        is_verified=user.is_verified,
        role=user.role,
        video_count=0,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.get("/{user_id}", response_model=UserPublic)
async def get_user(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user by ID."""
    # Get user with video count
    query = select(User).options(selectinload(User.videos)).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Check permissions (users can only see their own profile unless admin)
    if current_user.role != UserRole.ADMIN and current_user.id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    return UserPublic(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        bio=user.bio,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        is_verified=user.is_verified,
        role=user.role,
        video_count=len(user.videos),
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.put("/{user_id}", response_model=UserPublic)
async def update_user(
    user_id: uuid.UUID,
    user_data: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Update user information."""
    # Get user
    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Check permissions (users can only update their own profile unless admin)
    if current_user.role != UserRole.ADMIN and current_user.id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Non-admin users cannot change certain fields
    if current_user.role != UserRole.ADMIN:
        user_data.is_active = None
        user_data.is_verified = None
        user_data.role = None
    
    # Check if new email is already taken
    if user_data.email and user_data.email != user.email:
        if await auth_service.is_email_taken(db, user_data.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
    
    # Check if new username is already taken
    if user_data.username and user_data.username != user.username:
        if await auth_service.is_username_taken(db, user_data.username):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already taken"
            )
    
    # Update user fields
    update_data = user_data.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    
    await db.commit()
    await db.refresh(user)
    
    # Get video count
    video_count_query = select(func.count()).select_from(Video).where(Video.owner_id == user.id)
    video_count_result = await db.execute(video_count_query)
    video_count = video_count_result.scalar()
    
    return UserPublic(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        bio=user.bio,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        is_verified=user.is_verified,
        role=user.role,
        video_count=video_count,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.delete("/{user_id}", response_model=MessageResponse)
async def delete_user(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete user (admin only)."""
    # Get user
    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Cannot delete yourself
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )
    
    # Delete user (cascade will handle related records)
    await db.delete(user)
    await db.commit()
    
    return MessageResponse(
        message=f"User {user.username} deleted successfully",
        success=True,
    )


@router.get("/{user_id}/profile", response_model=UserProfile)
async def get_user_profile(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed user profile."""
    # Get user with videos
    query = select(User).options(selectinload(User.videos)).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Calculate statistics
    total_views = sum(video.view_count for video in user.videos)
    total_downloads = sum(video.download_count for video in user.videos)
    featured_videos_count = sum(1 for video in user.videos if video.is_featured)
    
    return UserProfile(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        bio=user.bio,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        is_verified=user.is_verified,
        role=user.role,
        video_count=len(user.videos),
        total_views=total_views,
        total_downloads=total_downloads,
        featured_videos_count=featured_videos_count,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.get("/{user_id}/stats", response_model=UserStats)
async def get_user_stats(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user statistics."""
    # Check permissions
    if current_user.role != UserRole.ADMIN and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Get user with all related data
    query = (
        select(User)
        .options(
            selectinload(User.videos).selectinload(Video.processing_jobs),
            selectinload(User.videos).selectinload(Video.upload_sessions),
        )
        .where(User.id == user_id)
    )
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Calculate statistics
    total_views = sum(video.view_count for video in user.videos)
    total_downloads = sum(video.download_count for video in user.videos)
    total_file_size_mb = sum(video.file_size_mb for video in user.videos)
    featured_videos_count = sum(1 for video in user.videos if video.is_featured)
    processing_jobs_count = sum(len(video.processing_jobs) for video in user.videos)
    active_upload_sessions = sum(
        len([session for session in video.upload_sessions if session.status == "in_progress"])
        for video in user.videos
    )
    
    return UserStats(
        user_id=user.id,
        video_count=len(user.videos),
        total_views=total_views,
        total_downloads=total_downloads,
        total_file_size_mb=total_file_size_mb,
        featured_videos_count=featured_videos_count,
        processing_jobs_count=processing_jobs_count,
        active_upload_sessions=active_upload_sessions,
    )
