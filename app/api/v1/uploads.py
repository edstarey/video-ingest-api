"""File upload management endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_active_user, get_pagination_params
from app.core.config import get_settings
from app.db.session import get_db
from app.models.upload_session import UploadSession, UploadStatus
from app.models.user import User
from app.models.video import Video, VideoStatus
from app.schemas.common import MessageResponse, PaginatedResponse, ProgressInfo
from app.schemas.upload import (
    UploadCompleteRequest,
    UploadCompleteResponse,
    UploadSessionCreate,
    UploadSessionList,
    UploadSessionResponse,
)
from app.schemas.video import VideoUploadRequest, VideoUploadResponse

router = APIRouter()
settings = get_settings()


@router.post("/initiate", response_model=VideoUploadResponse, status_code=status.HTTP_201_CREATED)
async def initiate_video_upload(
    upload_request: VideoUploadRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Initiate a video upload session."""
    # Create video record
    video = Video(
        title=upload_request.title,
        description=upload_request.description,
        filename=upload_request.filename,
        original_filename=upload_request.filename,
        file_size=upload_request.file_size,
        mime_type=upload_request.mime_type,
        file_extension=upload_request.filename.split('.')[-1].lower(),
        s3_bucket=settings.s3_bucket_name,
        s3_key=f"videos/{current_user.id}/{uuid.uuid4()}/{upload_request.filename}",
        status=VideoStatus.UPLOADING,
        visibility=upload_request.visibility,
        owner_id=current_user.id,
    )
    
    db.add(video)
    await db.commit()
    await db.refresh(video)
    
    # Create upload session
    session_token = str(uuid.uuid4())
    total_chunks = (upload_request.file_size + upload_request.chunk_size - 1) // upload_request.chunk_size
    expires_at = datetime.utcnow() + timedelta(hours=24)
    
    upload_session = UploadSession(
        session_token=session_token,
        status=UploadStatus.INITIATED,
        filename=upload_request.filename,
        file_size=upload_request.file_size,
        mime_type=upload_request.mime_type,
        chunk_size=upload_request.chunk_size,
        total_chunks=total_chunks,
        s3_bucket=settings.s3_bucket_name,
        s3_key=video.s3_key,
        expires_at=expires_at,
        video_id=video.id,
    )
    
    db.add(upload_session)
    await db.commit()
    await db.refresh(upload_session)
    
    # Generate presigned URLs for each chunk
    upload_urls = []
    for chunk_num in range(1, total_chunks + 1):
        # In a real implementation, you would generate presigned S3 URLs here
        upload_url = f"https://example.com/upload/{session_token}/chunk/{chunk_num}"
        upload_urls.append(upload_url)
    
    return VideoUploadResponse(
        video_id=video.id,
        upload_session_id=upload_session.id,
        session_token=session_token,
        upload_urls=upload_urls,
        expires_at=expires_at.isoformat(),
    )


@router.get("/sessions", response_model=PaginatedResponse[UploadSessionList])
async def list_upload_sessions(
    pagination: dict = Depends(get_pagination_params),
    status_filter: Optional[UploadStatus] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List user's upload sessions."""
    # Build query for user's sessions
    query = select(UploadSession).where(
        UploadSession.video_id.in_(
            select(Video.id).where(Video.owner_id == current_user.id)
        )
    )
    
    if status_filter:
        query = query.where(UploadSession.status == status_filter)
    
    # Get total count
    from sqlalchemy import func
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Apply pagination
    query = query.order_by(UploadSession.created_at.desc()).offset(pagination["skip"]).limit(pagination["limit"])
    result = await db.execute(query)
    sessions = result.scalars().all()
    
    # Convert to response format
    session_list = []
    for session in sessions:
        session_list.append(UploadSessionList(
            id=session.id,
            filename=session.filename,
            file_size=session.file_size,
            status=session.status,
            progress_percentage=session.progress_percentage,
            created_at=session.created_at.isoformat(),
            expires_at=session.expires_at.isoformat(),
            video_id=session.video_id,
        ))
    
    pages = (total + pagination["size"] - 1) // pagination["size"]
    
    return PaginatedResponse(
        items=session_list,
        total=total,
        page=pagination["page"],
        size=pagination["size"],
        pages=pages,
        has_next=pagination["page"] < pages,
        has_prev=pagination["page"] > 1,
    )


@router.get("/sessions/{session_id}", response_model=UploadSessionResponse)
async def get_upload_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get upload session details."""
    # Get session
    query = select(UploadSession).where(UploadSession.id == session_id)
    result = await db.execute(query)
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upload session not found"
        )
    
    # Check ownership
    if session.video_id:
        video_query = select(Video).where(Video.id == session.video_id)
        video_result = await db.execute(video_query)
        video = video_result.scalar_one_or_none()
        
        if not video or video.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
    
    return UploadSessionResponse(
        id=session.id,
        filename=session.filename,
        file_size=session.file_size,
        mime_type=session.mime_type,
        chunk_size=session.chunk_size,
        session_token=session.session_token,
        status=session.status,
        total_chunks=session.total_chunks,
        uploaded_chunks=session.uploaded_chunks,
        bytes_uploaded=session.bytes_uploaded,
        progress=ProgressInfo(
            percentage=session.progress_percentage,
            current_step=f"Uploaded {session.uploaded_chunks}/{session.total_chunks} chunks",
            total_steps=session.total_chunks,
        ),
        s3_bucket=session.s3_bucket,
        s3_key=session.s3_key,
        s3_upload_id=session.s3_upload_id,
        expires_at=session.expires_at.isoformat(),
        video_id=session.video_id,
        error_message=session.error_message,
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


@router.post("/sessions/{session_id}/complete", response_model=UploadCompleteResponse)
async def complete_upload(
    session_id: uuid.UUID,
    complete_request: UploadCompleteRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Complete an upload session."""
    # Get session
    query = select(UploadSession).where(UploadSession.id == session_id)
    result = await db.execute(query)
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upload session not found"
        )
    
    # Check ownership
    if session.video_id:
        video_query = select(Video).where(Video.id == session.video_id)
        video_result = await db.execute(video_query)
        video = video_result.scalar_one_or_none()
        
        if not video or video.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
    
    # Check if all chunks are uploaded
    if session.uploaded_chunks != session.total_chunks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Not all chunks have been uploaded"
        )
    
    # Update session status
    session.status = UploadStatus.COMPLETED
    session.completed_at = datetime.utcnow()
    session.file_hash = complete_request.file_hash
    if complete_request.metadata:
        session.session_metadata = complete_request.metadata
    
    # Update video status
    if video:
        video.status = VideoStatus.UPLOADED
    
    await db.commit()
    
    return UploadCompleteResponse(
        video_id=video.id if video else session.video_id,
        upload_session_id=session.id,
        status=session.status,
        file_url=None,  # Would be set after processing
        processing_started=True,  # Would trigger background processing
        estimated_processing_time=300,  # 5 minutes estimate
    )


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
async def cancel_upload_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Cancel an upload session."""
    # Get session
    query = select(UploadSession).where(UploadSession.id == session_id)
    result = await db.execute(query)
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upload session not found"
        )
    
    # Check ownership
    if session.video_id:
        video_query = select(Video).where(Video.id == session.video_id)
        video_result = await db.execute(video_query)
        video = video_result.scalar_one_or_none()
        
        if not video or video.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
    
    # Cannot cancel completed sessions
    if session.status == UploadStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel completed upload session"
        )
    
    # Update session status
    session.status = UploadStatus.CANCELLED
    await db.commit()
    
    return MessageResponse(
        message="Upload session cancelled successfully",
        success=True,
    )
