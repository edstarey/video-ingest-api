#!/usr/bin/env python3
"""Database seeding script for development and testing."""

import asyncio
import uuid
from datetime import datetime, timedelta

from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import AsyncSessionLocal
from app.models import (
    ProcessingJob,
    UploadSession,
    User,
    Video,
    JobStatus,
    JobType,
    UploadStatus,
    UserRole,
    VideoStatus,
    VideoVisibility,
)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


async def create_sample_users(db: AsyncSession) -> list[User]:
    """Create sample users for development."""
    users = [
        User(
            email="admin@videoingest.com",
            username="admin",
            full_name="System Administrator",
            hashed_password=hash_password("admin123"),
            role=UserRole.ADMIN,
            is_active=True,
            is_verified=True,
            bio="System administrator account",
        ),
        User(
            email="john.doe@example.com",
            username="johndoe",
            full_name="John Doe",
            hashed_password=hash_password("password123"),
            role=UserRole.USER,
            is_active=True,
            is_verified=True,
            bio="Content creator and video enthusiast",
        ),
        User(
            email="jane.smith@example.com",
            username="janesmith",
            full_name="Jane Smith",
            hashed_password=hash_password("password123"),
            role=UserRole.USER,
            is_active=True,
            is_verified=False,
            bio="Digital marketing specialist",
        ),
        User(
            email="test.user@example.com",
            username="testuser",
            full_name="Test User",
            hashed_password=hash_password("test123"),
            role=UserRole.USER,
            is_active=False,
            is_verified=False,
            bio="Test account for development",
        ),
    ]

    for user in users:
        db.add(user)
    
    await db.commit()
    
    for user in users:
        await db.refresh(user)
    
    return users


async def create_sample_videos(db: AsyncSession, users: list[User]) -> list[Video]:
    """Create sample videos for development."""
    settings = get_settings()
    
    videos = [
        Video(
            title="Introduction to FastAPI",
            description="A comprehensive guide to building APIs with FastAPI",
            filename="intro-fastapi.mp4",
            original_filename="Introduction to FastAPI.mp4",
            file_size=157286400,  # ~150MB
            mime_type="video/mp4",
            file_extension="mp4",
            s3_bucket=settings.s3_bucket_name,
            s3_key="videos/intro-fastapi.mp4",
            duration_seconds=1800.0,  # 30 minutes
            width=1920,
            height=1080,
            frame_rate=30.0,
            bitrate=8000000,
            codec="h264",
            status=VideoStatus.PROCESSED,
            visibility=VideoVisibility.PUBLIC,
            view_count=1250,
            download_count=45,
            is_featured=True,
            owner_id=users[1].id,  # John Doe
            video_metadata={
                "tags": ["fastapi", "python", "api", "tutorial"],
                "category": "education",
                "language": "en",
            },
        ),
        Video(
            title="Database Design Best Practices",
            description="Learn how to design efficient and scalable databases",
            filename="db-design.mp4",
            original_filename="Database Design Best Practices.mp4",
            file_size=209715200,  # ~200MB
            mime_type="video/mp4",
            file_extension="mp4",
            s3_bucket=settings.s3_bucket_name,
            s3_key="videos/db-design.mp4",
            duration_seconds=2700.0,  # 45 minutes
            width=1920,
            height=1080,
            frame_rate=24.0,
            bitrate=6000000,
            codec="h264",
            status=VideoStatus.PROCESSED,
            visibility=VideoVisibility.PUBLIC,
            view_count=890,
            download_count=23,
            owner_id=users[2].id,  # Jane Smith
            video_metadata={
                "tags": ["database", "design", "sql", "postgresql"],
                "category": "education",
                "language": "en",
            },
        ),
        Video(
            title="Private Video Example",
            description="This is a private video for testing",
            filename="private-video.mp4",
            original_filename="Private Video.mp4",
            file_size=52428800,  # ~50MB
            mime_type="video/mp4",
            file_extension="mp4",
            s3_bucket=settings.s3_bucket_name,
            s3_key="videos/private-video.mp4",
            duration_seconds=600.0,  # 10 minutes
            width=1280,
            height=720,
            frame_rate=30.0,
            bitrate=4000000,
            codec="h264",
            status=VideoStatus.PROCESSED,
            visibility=VideoVisibility.PRIVATE,
            view_count=5,
            download_count=1,
            owner_id=users[1].id,  # John Doe
            video_metadata={
                "tags": ["private", "test"],
                "category": "personal",
                "language": "en",
            },
        ),
        Video(
            title="Processing Video",
            description="This video is currently being processed",
            filename="processing-video.mp4",
            original_filename="Processing Video.mp4",
            file_size=104857600,  # ~100MB
            mime_type="video/mp4",
            file_extension="mp4",
            s3_bucket=settings.s3_bucket_name,
            s3_key="videos/processing-video.mp4",
            status=VideoStatus.PROCESSING,
            visibility=VideoVisibility.PRIVATE,
            view_count=0,
            download_count=0,
            owner_id=users[2].id,  # Jane Smith
            video_metadata={
                "tags": ["processing", "test"],
                "category": "test",
                "language": "en",
            },
        ),
    ]

    for video in videos:
        db.add(video)
    
    await db.commit()
    
    for video in videos:
        await db.refresh(video)
    
    return videos


async def create_sample_upload_sessions(
    db: AsyncSession, videos: list[Video]
) -> list[UploadSession]:
    """Create sample upload sessions for development."""
    settings = get_settings()
    
    upload_sessions = [
        UploadSession(
            session_token="upload_session_123456789",
            status=UploadStatus.COMPLETED,
            filename="intro-fastapi.mp4",
            file_size=157286400,
            mime_type="video/mp4",
            file_hash="a1b2c3d4e5f6789012345678901234567890abcdef1234567890abcdef123456",
            bytes_uploaded=157286400,
            chunk_size=5242880,  # 5MB chunks
            total_chunks=30,
            uploaded_chunks=30,
            s3_upload_id="upload123456789",
            s3_bucket=settings.s3_bucket_name,
            s3_key="videos/intro-fastapi.mp4",
            expires_at=datetime.utcnow() + timedelta(hours=24),
            started_at=datetime.utcnow() - timedelta(hours=2),
            completed_at=datetime.utcnow() - timedelta(hours=1, minutes=30),
            video_id=videos[0].id,
        ),
        UploadSession(
            session_token="upload_session_987654321",
            status=UploadStatus.IN_PROGRESS,
            filename="new-upload.mp4",
            file_size=104857600,
            mime_type="video/mp4",
            bytes_uploaded=52428800,  # 50% uploaded
            chunk_size=5242880,
            total_chunks=20,
            uploaded_chunks=10,
            s3_upload_id="upload987654321",
            s3_bucket=settings.s3_bucket_name,
            s3_key="videos/new-upload.mp4",
            expires_at=datetime.utcnow() + timedelta(hours=22),
            started_at=datetime.utcnow() - timedelta(minutes=30),
        ),
    ]

    for session in upload_sessions:
        db.add(session)
    
    await db.commit()
    
    for session in upload_sessions:
        await db.refresh(session)
    
    return upload_sessions


async def create_sample_processing_jobs(
    db: AsyncSession, videos: list[Video]
) -> list[ProcessingJob]:
    """Create sample processing jobs for development."""
    processing_jobs = [
        ProcessingJob(
            job_type=JobType.TRANSCODING,
            status=JobStatus.COMPLETED,
            celery_task_id="task_123456789",
            worker_name="worker-01",
            progress_percentage=100,
            current_step="Completed",
            total_steps=5,
            started_at=datetime.utcnow() - timedelta(hours=2),
            completed_at=datetime.utcnow() - timedelta(hours=1, minutes=45),
            retry_count=0,
            processing_time_seconds=900,  # 15 minutes
            job_config={
                "output_format": "mp4",
                "resolution": "1080p",
                "bitrate": "8000k",
            },
            job_result={
                "output_file": "videos/intro-fastapi.mp4",
                "file_size": 157286400,
                "duration": 1800.0,
            },
            video_id=videos[0].id,
        ),
        ProcessingJob(
            job_type=JobType.THUMBNAIL_GENERATION,
            status=JobStatus.RUNNING,
            celery_task_id="task_987654321",
            worker_name="worker-02",
            progress_percentage=75,
            current_step="Generating thumbnails",
            total_steps=3,
            started_at=datetime.utcnow() - timedelta(minutes=10),
            retry_count=0,
            job_config={
                "thumbnail_count": 10,
                "thumbnail_size": "320x180",
            },
            video_id=videos[3].id,  # Processing video
        ),
    ]

    for job in processing_jobs:
        db.add(job)
    
    await db.commit()
    
    for job in processing_jobs:
        await db.refresh(job)
    
    return processing_jobs


async def seed_database():
    """Seed the database with sample data."""
    print("🌱 Starting database seeding...")
    
    async with AsyncSessionLocal() as db:
        try:
            # Create sample data
            print("👥 Creating sample users...")
            users = await create_sample_users(db)
            print(f"✅ Created {len(users)} users")
            
            print("🎥 Creating sample videos...")
            videos = await create_sample_videos(db, users)
            print(f"✅ Created {len(videos)} videos")
            
            print("📤 Creating sample upload sessions...")
            upload_sessions = await create_sample_upload_sessions(db, videos)
            print(f"✅ Created {len(upload_sessions)} upload sessions")
            
            print("⚙️ Creating sample processing jobs...")
            processing_jobs = await create_sample_processing_jobs(db, videos)
            print(f"✅ Created {len(processing_jobs)} processing jobs")
            
            print("🎉 Database seeding completed successfully!")
            
        except Exception as e:
            print(f"❌ Error seeding database: {e}")
            await db.rollback()
            raise


if __name__ == "__main__":
    asyncio.run(seed_database())
