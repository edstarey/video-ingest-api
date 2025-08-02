"""Unit tests for database models."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    ProcessingJob,
    UploadSession,
    User,
    Video,
    JobPriority,
    JobStatus,
    JobType,
    UploadStatus,
    UserRole,
    VideoStatus,
    VideoVisibility,
)


@pytest.mark.unit
async def test_user_model_creation(test_db_session: AsyncSession):
    """Test user model creation and properties."""
    user = User(
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        hashed_password="hashed_password_123",
        role=UserRole.USER,
        is_active=True,
        is_verified=True,
        bio="Test user bio",
    )
    
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)
    
    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.username == "testuser"
    assert user.full_name == "Test User"
    assert user.role == UserRole.USER
    assert user.is_active is True
    assert user.is_verified is True
    assert user.bio == "Test user bio"
    assert user.created_at is not None
    assert user.updated_at is not None
    assert not user.is_admin


@pytest.mark.unit
async def test_user_admin_property(test_db_session: AsyncSession):
    """Test user admin property."""
    admin_user = User(
        email="admin@example.com",
        username="admin",
        full_name="Admin User",
        hashed_password="hashed_password_123",
        role=UserRole.ADMIN,
    )
    
    test_db_session.add(admin_user)
    await test_db_session.commit()
    await test_db_session.refresh(admin_user)
    
    assert admin_user.is_admin


@pytest.mark.unit
async def test_video_model_creation(test_db_session: AsyncSession):
    """Test video model creation and properties."""
    # First create a user
    user = User(
        email="owner@example.com",
        username="owner",
        full_name="Video Owner",
        hashed_password="hashed_password_123",
        role=UserRole.USER,
    )
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)
    
    # Create video
    video = Video(
        title="Test Video",
        description="A test video",
        filename="test-video.mp4",
        original_filename="Test Video.mp4",
        file_size=104857600,  # 100MB
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key="videos/test-video.mp4",
        duration_seconds=1800.0,  # 30 minutes
        width=1920,
        height=1080,
        frame_rate=30.0,
        bitrate=8000000,
        codec="h264",
        status=VideoStatus.PROCESSED,
        visibility=VideoVisibility.PUBLIC,
        owner_id=user.id,
        video_metadata={"tags": ["test", "video"], "category": "test"},
    )
    
    test_db_session.add(video)
    await test_db_session.commit()
    await test_db_session.refresh(video)
    
    assert video.id is not None
    assert video.title == "Test Video"
    assert video.description == "A test video"
    assert video.file_size == 104857600
    assert video.duration_seconds == 1800.0
    assert video.status == VideoStatus.PROCESSED
    assert video.visibility == VideoVisibility.PUBLIC
    assert video.owner_id == user.id
    assert video.video_metadata == {"tags": ["test", "video"], "category": "test"}
    assert video.created_at is not None
    assert video.updated_at is not None


@pytest.mark.unit
async def test_video_properties(test_db_session: AsyncSession):
    """Test video model properties."""
    user = User(
        email="owner@example.com",
        username="owner",
        full_name="Video Owner",
        hashed_password="hashed_password_123",
        role=UserRole.USER,
    )
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)
    
    video = Video(
        title="Test Video",
        filename="test-video.mp4",
        original_filename="Test Video.mp4",
        file_size=104857600,  # 100MB
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key="videos/test-video.mp4",
        duration_seconds=3661.0,  # 1 hour, 1 minute, 1 second
        status=VideoStatus.PROCESSED,
        visibility=VideoVisibility.PUBLIC,
        owner_id=user.id,
    )
    
    test_db_session.add(video)
    await test_db_session.commit()
    await test_db_session.refresh(video)
    
    assert video.is_public is True
    assert video.is_processed is True
    assert video.file_size_mb == 100.0
    assert video.duration_formatted == "01:01:01"


@pytest.mark.unit
async def test_upload_session_model(test_db_session: AsyncSession):
    """Test upload session model creation and properties."""
    upload_session = UploadSession(
        session_token="test_session_123",
        status=UploadStatus.IN_PROGRESS,
        filename="test-upload.mp4",
        file_size=52428800,  # 50MB
        mime_type="video/mp4",
        file_hash="abc123def456",
        bytes_uploaded=26214400,  # 25MB (50% uploaded)
        chunk_size=5242880,  # 5MB chunks
        total_chunks=10,
        uploaded_chunks=5,
        s3_bucket="test-bucket",
        s3_key="uploads/test-upload.mp4",
        expires_at=datetime.utcnow() + timedelta(hours=24),
        session_metadata={"client_ip": "127.0.0.1"},
    )
    
    test_db_session.add(upload_session)
    await test_db_session.commit()
    await test_db_session.refresh(upload_session)
    
    assert upload_session.id is not None
    assert upload_session.session_token == "test_session_123"
    assert upload_session.status == UploadStatus.IN_PROGRESS
    assert upload_session.progress_percentage == 50.0
    assert upload_session.remaining_chunks == 5
    assert not upload_session.is_completed
    assert not upload_session.is_failed
    assert not upload_session.is_expired


@pytest.mark.unit
async def test_processing_job_model(test_db_session: AsyncSession):
    """Test processing job model creation and properties."""
    # Create user and video first
    user = User(
        email="owner@example.com",
        username="owner",
        full_name="Video Owner",
        hashed_password="hashed_password_123",
        role=UserRole.USER,
    )
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)
    
    video = Video(
        title="Test Video",
        filename="test-video.mp4",
        original_filename="Test Video.mp4",
        file_size=104857600,
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key="videos/test-video.mp4",
        status=VideoStatus.PROCESSING,
        visibility=VideoVisibility.PRIVATE,
        owner_id=user.id,
    )
    test_db_session.add(video)
    await test_db_session.commit()
    await test_db_session.refresh(video)
    
    # Create processing job
    job = ProcessingJob(
        job_type=JobType.TRANSCODING,
        status=JobStatus.RUNNING,
        priority=JobPriority.HIGH,
        celery_task_id="task_123456",
        worker_name="worker-01",
        progress_percentage=75,
        current_step="Encoding video",
        total_steps=5,
        started_at=datetime.utcnow() - timedelta(minutes=10),
        retry_count=0,
        max_retries=3,
        job_config={"output_format": "mp4", "resolution": "1080p"},
        video_id=video.id,
    )
    
    test_db_session.add(job)
    await test_db_session.commit()
    await test_db_session.refresh(job)
    
    assert job.id is not None
    assert job.job_type == JobType.TRANSCODING
    assert job.status == JobStatus.RUNNING
    assert job.priority == JobPriority.HIGH
    assert job.progress_percentage == 75
    assert job.video_id == video.id
    assert job.is_running is True
    assert not job.is_completed
    assert not job.is_failed
    assert job.can_retry is False  # Not failed yet
    assert job.is_high_priority is True


@pytest.mark.unit
async def test_model_relationships(test_db_session: AsyncSession):
    """Test model relationships work correctly."""
    # Create user
    user = User(
        email="owner@example.com",
        username="owner",
        full_name="Video Owner",
        hashed_password="hashed_password_123",
        role=UserRole.USER,
    )
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)
    
    # Create video
    video = Video(
        title="Test Video",
        filename="test-video.mp4",
        original_filename="Test Video.mp4",
        file_size=104857600,
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key="videos/test-video.mp4",
        status=VideoStatus.PROCESSING,
        visibility=VideoVisibility.PRIVATE,
        owner_id=user.id,
    )
    test_db_session.add(video)
    await test_db_session.commit()
    await test_db_session.refresh(video)
    
    # Create upload session
    upload_session = UploadSession(
        session_token="test_session_123",
        status=UploadStatus.COMPLETED,
        filename="test-video.mp4",
        file_size=104857600,
        mime_type="video/mp4",
        bytes_uploaded=104857600,
        chunk_size=5242880,
        total_chunks=20,
        uploaded_chunks=20,
        s3_bucket="test-bucket",
        s3_key="videos/test-video.mp4",
        expires_at=datetime.utcnow() + timedelta(hours=24),
        video_id=video.id,
    )
    test_db_session.add(upload_session)
    
    # Create processing job
    job = ProcessingJob(
        job_type=JobType.TRANSCODING,
        status=JobStatus.COMPLETED,
        priority=JobPriority.NORMAL,
        progress_percentage=100,
        video_id=video.id,
    )
    test_db_session.add(job)
    
    await test_db_session.commit()
    
    # Test relationships
    await test_db_session.refresh(user, ["videos"])
    await test_db_session.refresh(video, ["owner", "upload_sessions", "processing_jobs"])
    
    assert len(user.videos) == 1
    assert user.videos[0].id == video.id
    assert video.owner.id == user.id
    assert len(video.upload_sessions) == 1
    assert video.upload_sessions[0].id == upload_session.id
    assert len(video.processing_jobs) == 1
    assert video.processing_jobs[0].id == job.id
