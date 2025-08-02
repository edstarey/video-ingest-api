"""Video management endpoints."""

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
    get_optional_current_user,
    get_pagination_params,
)
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.video import Video, VideoStatus, VideoVisibility
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.video import (
    VideoCreate,
    VideoList,
    VideoOwner,
    VideoPublic,
    VideoStats,
    VideoUpdate,
)

router = APIRouter()


@router.get("/", response_model=PaginatedResponse[VideoList])
async def list_videos(
    pagination: dict = Depends(get_pagination_params),
    status_filter: Optional[VideoStatus] = Query(None, alias="status", description="Filter by status"),
    visibility: Optional[VideoVisibility] = Query(None, description="Filter by visibility"),
    owner_id: Optional[uuid.UUID] = Query(None, description="Filter by owner"),
    is_featured: Optional[bool] = Query(None, description="Filter by featured status"),
    search: Optional[str] = Query(None, description="Search by title or description"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List videos with filtering and pagination."""
    # Build query
    query = select(Video).options(selectinload(Video.owner))
    
    # Apply visibility filter based on user permissions
    if current_user is None:
        # Anonymous users can only see public videos
        query = query.where(Video.visibility == VideoVisibility.PUBLIC)
    elif current_user.role != UserRole.ADMIN:
        # Regular users can see public videos and their own videos
        query = query.where(
            (Video.visibility == VideoVisibility.PUBLIC) |
            (Video.owner_id == current_user.id)
        )
    # Admins can see all videos (no additional filter)
    
    # Apply other filters
    if status_filter:
        query = query.where(Video.status == status_filter)
    if visibility and (current_user and current_user.role == UserRole.ADMIN):
        # Only admins can filter by visibility
        query = query.where(Video.visibility == visibility)
    if owner_id:
        query = query.where(Video.owner_id == owner_id)
    if is_featured is not None:
        query = query.where(Video.is_featured == is_featured)
    if search:
        search_term = f"%{search}%"
        query = query.where(
            (Video.title.ilike(search_term)) |
            (Video.description.ilike(search_term))
        )
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Apply pagination and ordering
    query = query.order_by(Video.created_at.desc()).offset(pagination["skip"]).limit(pagination["limit"])
    result = await db.execute(query)
    videos = result.scalars().all()
    
    # Convert to response format
    video_list = []
    for video in videos:
        video_list.append(VideoList(
            id=video.id,
            title=video.title,
            description=video.description,
            thumbnail_url=video.thumbnail_url,
            duration_formatted=video.duration_formatted,
            status=video.status,
            visibility=video.visibility,
            view_count=video.view_count,
            is_featured=video.is_featured,
            owner=VideoOwner(
                id=video.owner.id,
                username=video.owner.username,
                full_name=video.owner.full_name,
                avatar_url=video.owner.avatar_url,
            ),
            created_at=video.created_at.isoformat(),
        ))
    
    pages = (total + pagination["size"] - 1) // pagination["size"]
    
    return PaginatedResponse(
        items=video_list,
        total=total,
        page=pagination["page"],
        size=pagination["size"],
        pages=pages,
        has_next=pagination["page"] < pages,
        has_prev=pagination["page"] > 1,
    )


@router.post("/", response_model=VideoPublic, status_code=status.HTTP_201_CREATED)
async def create_video(
    video_data: VideoCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new video record (without file upload)."""
    # Create video record
    video = Video(
        title=video_data.title,
        description=video_data.description,
        filename=video_data.filename,
        original_filename=video_data.filename,
        file_size=video_data.file_size,
        mime_type=video_data.mime_type,
        file_extension=video_data.filename.split('.')[-1].lower(),
        s3_bucket="placeholder",  # Will be updated during upload
        s3_key="placeholder",     # Will be updated during upload
        status=VideoStatus.UPLOADING,
        visibility=video_data.visibility,
        video_metadata=video_data.video_metadata,
        owner_id=current_user.id,
    )
    
    db.add(video)
    await db.commit()
    await db.refresh(video)
    
    # Load owner for response
    await db.refresh(video, ["owner"])
    
    return _convert_to_video_public(video)


@router.get("/{video_id}", response_model=VideoPublic)
async def get_video(
    video_id: uuid.UUID,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get video by ID."""
    # Get video with owner
    query = select(Video).options(selectinload(Video.owner)).where(Video.id == video_id)
    result = await db.execute(query)
    video = result.scalar_one_or_none()
    
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )
    
    # Check permissions
    if not _can_access_video(video, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to access this video"
        )
    
    # Increment view count for public access
    if current_user is None or current_user.id != video.owner_id:
        video.view_count += 1
        await db.commit()
        await db.refresh(video)

    return _convert_to_video_public(video)


@router.put("/{video_id}", response_model=VideoPublic)
async def update_video(
    video_id: uuid.UUID,
    video_data: VideoUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Update video information."""
    # Get video
    query = select(Video).options(selectinload(Video.owner)).where(Video.id == video_id)
    result = await db.execute(query)
    video = result.scalar_one_or_none()
    
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )
    
    # Check permissions (owner or admin)
    if current_user.role != UserRole.ADMIN and current_user.id != video.owner_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to update this video"
        )
    
    # Non-admin users cannot change certain fields
    if current_user.role != UserRole.ADMIN:
        video_data.is_featured = None
        video_data.is_archived = None
    
    # Update video fields
    update_data = video_data.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in update_data.items():
        setattr(video, field, value)
    
    await db.commit()
    await db.refresh(video)
    
    return _convert_to_video_public(video)


@router.delete("/{video_id}", response_model=MessageResponse)
async def delete_video(
    video_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete video."""
    # Get video
    query = select(Video).where(Video.id == video_id)
    result = await db.execute(query)
    video = result.scalar_one_or_none()
    
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )
    
    # Check permissions (owner or admin)
    if current_user.role != UserRole.ADMIN and current_user.id != video.owner_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to delete this video"
        )
    
    # Delete video (cascade will handle related records)
    await db.delete(video)
    await db.commit()
    
    return MessageResponse(
        message=f"Video '{video.title}' deleted successfully",
        success=True,
    )


def _can_access_video(video: Video, current_user: Optional[User]) -> bool:
    """Check if user can access the video."""
    # Public videos are accessible to everyone
    if video.visibility == VideoVisibility.PUBLIC:
        return True
    
    # Private/unlisted videos require authentication
    if current_user is None:
        return False
    
    # Admins can access all videos
    if current_user.role == UserRole.ADMIN:
        return True
    
    # Owners can access their own videos
    if current_user.id == video.owner_id:
        return True
    
    return False


def _convert_to_video_public(video: Video) -> VideoPublic:
    """Convert Video model to VideoPublic schema."""
    from app.schemas.common import FileInfo, S3Info
    
    return VideoPublic(
        id=video.id,
        title=video.title,
        description=video.description,
        visibility=video.visibility,
        video_metadata=video.video_metadata,
        filename=video.filename,
        original_filename=video.original_filename,
        file_info=FileInfo(
            filename=video.original_filename,
            size=video.file_size,
            mime_type=video.mime_type,
            extension=video.file_extension,
        ),
        s3_info=S3Info(
            bucket=video.s3_bucket,
            key=video.s3_key,
            version_id=video.s3_version_id,
        ) if video.s3_bucket != "placeholder" else None,
        duration_seconds=video.duration_seconds,
        duration_formatted=video.duration_formatted,
        width=video.width,
        height=video.height,
        frame_rate=video.frame_rate,
        bitrate=video.bitrate,
        codec=video.codec,
        status=video.status,
        thumbnail_url=video.thumbnail_url,
        view_count=video.view_count,
        download_count=video.download_count,
        is_featured=video.is_featured,
        owner=VideoOwner(
            id=video.owner.id,
            username=video.owner.username,
            full_name=video.owner.full_name,
            avatar_url=video.owner.avatar_url,
        ),
        created_at=video.created_at,
        updated_at=video.updated_at,
    )


@router.get("/{video_id}/stats", response_model=VideoStats)
async def get_video_stats(
    video_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get video statistics."""
    # Get video with related data
    query = (
        select(Video)
        .options(
            selectinload(Video.processing_jobs),
            selectinload(Video.upload_sessions),
        )
        .where(Video.id == video_id)
    )
    result = await db.execute(query)
    video = result.scalar_one_or_none()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    # Check permissions (owner or admin)
    if current_user.role != UserRole.ADMIN and current_user.id != video.owner_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to view video statistics"
        )

    return VideoStats(
        video_id=video.id,
        view_count=video.view_count,
        download_count=video.download_count,
        processing_jobs_count=len(video.processing_jobs),
        upload_sessions_count=len(video.upload_sessions),
        file_size_mb=video.file_size_mb,
        storage_cost_estimate=None,  # Could be calculated based on S3 pricing
    )


@router.post("/{video_id}/download")
async def download_video(
    video_id: uuid.UUID,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate download URL for video."""
    # Get video
    query = select(Video).where(Video.id == video_id)
    result = await db.execute(query)
    video = result.scalar_one_or_none()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    # Check permissions
    if not _can_access_video(video, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to download this video"
        )

    # Check if video is processed
    if video.status != VideoStatus.PROCESSED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Video is not ready for download"
        )

    # Increment download count
    video.download_count += 1
    await db.commit()

    # In a real implementation, you would generate a presigned S3 URL here
    # For now, return a placeholder
    return {
        "download_url": f"https://example.com/download/{video.s3_key}",
        "expires_in": 3600,  # 1 hour
        "filename": video.original_filename,
    }


@router.post("/{video_id}/feature", response_model=MessageResponse)
async def feature_video(
    video_id: uuid.UUID,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Feature a video (admin only)."""
    # Get video
    query = select(Video).where(Video.id == video_id)
    result = await db.execute(query)
    video = result.scalar_one_or_none()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    video.is_featured = True
    await db.commit()

    return MessageResponse(
        message=f"Video '{video.title}' has been featured",
        success=True,
    )


@router.delete("/{video_id}/feature", response_model=MessageResponse)
async def unfeature_video(
    video_id: uuid.UUID,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove featured status from video (admin only)."""
    # Get video
    query = select(Video).where(Video.id == video_id)
    result = await db.execute(query)
    video = result.scalar_one_or_none()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    video.is_featured = False
    await db.commit()

    return MessageResponse(
        message=f"Video '{video.title}' is no longer featured",
        success=True,
    )
