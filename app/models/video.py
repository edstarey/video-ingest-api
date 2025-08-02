"""Video model for storing video metadata and information."""

from __future__ import annotations

import uuid
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.processing_job import ProcessingJob
    from app.models.upload_session import UploadSession
    from app.models.user import User


class VideoStatus(str, Enum):
    """Video processing status."""

    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    DELETED = "deleted"


class VideoVisibility(str, Enum):
    """Video visibility settings."""

    PUBLIC = "public"
    PRIVATE = "private"
    UNLISTED = "unlisted"


class Video(BaseModel):
    """Video model for storing video metadata and information."""

    __tablename__ = "videos"

    # Basic video information
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)

    # File information
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(10), nullable=False, index=True)

    # S3 storage information
    s3_bucket: Mapped[str] = mapped_column(String(100), nullable=False)
    s3_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    s3_version_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Video metadata
    duration_seconds: Mapped[Optional[float]] = mapped_column(Numeric(10, 3), nullable=True)
    width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    frame_rate: Mapped[Optional[float]] = mapped_column(Numeric(8, 3), nullable=True)
    bitrate: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    codec: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Processing status
    status: Mapped[VideoStatus] = mapped_column(
        String(20), default=VideoStatus.UPLOADING, nullable=False, index=True
    )
    visibility: Mapped[VideoVisibility] = mapped_column(
        String(20), default=VideoVisibility.PRIVATE, nullable=False, index=True
    )

    # Thumbnail information
    thumbnail_s3_key: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    thumbnail_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Additional metadata (JSON field for flexible data)
    video_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Analytics
    view_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    download_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Flags
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Foreign keys
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )

    # Relationships
    owner: Mapped[User] = relationship("User", back_populates="videos")
    upload_sessions: Mapped[list[UploadSession]] = relationship(
        "UploadSession", back_populates="video", cascade="all, delete-orphan"
    )
    processing_jobs: Mapped[list[ProcessingJob]] = relationship(
        "ProcessingJob", back_populates="video", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        """String representation of the video."""
        return f"<Video(id={self.id}, title={self.title}, status={self.status})>"

    @property
    def is_public(self) -> bool:
        """Check if video is publicly visible."""
        return self.visibility == VideoVisibility.PUBLIC

    @property
    def is_processed(self) -> bool:
        """Check if video has been successfully processed."""
        return self.status == VideoStatus.PROCESSED

    @property
    def file_size_mb(self) -> float:
        """Get file size in megabytes."""
        return self.file_size / (1024 * 1024)

    @property
    def duration_formatted(self) -> Optional[str]:
        """Get formatted duration string (HH:MM:SS)."""
        if self.duration_seconds is None:
            return None

        hours = int(self.duration_seconds // 3600)
        minutes = int((self.duration_seconds % 3600) // 60)
        seconds = int(self.duration_seconds % 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes:02d}:{seconds:02d}"
