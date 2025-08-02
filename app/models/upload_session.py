"""Upload session model for tracking video upload progress."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.video import Video


class UploadStatus(str, Enum):
    """Upload session status."""

    INITIATED = "initiated"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class UploadSession(BaseModel):
    """Upload session model for tracking video upload progress."""

    __tablename__ = "upload_sessions"

    # Session information
    session_token: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    status: Mapped[UploadStatus] = mapped_column(
        String(20), default=UploadStatus.INITIATED, nullable=False, index=True
    )

    # File information
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)  # SHA-256

    # Upload progress
    bytes_uploaded: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    chunk_size: Mapped[int] = mapped_column(Integer, nullable=False)
    total_chunks: Mapped[int] = mapped_column(Integer, nullable=False)
    uploaded_chunks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # S3 multipart upload information
    s3_upload_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    s3_bucket: Mapped[str] = mapped_column(String(100), nullable=False)
    s3_key: Mapped[str] = mapped_column(String(500), nullable=False)

    # Timing information
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Error information
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Additional metadata
    session_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Foreign keys
    video_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("videos.id"), nullable=True, index=True
    )

    # Relationships
    video: Mapped[Optional[Video]] = relationship("Video", back_populates="upload_sessions")

    def __repr__(self) -> str:
        """String representation of the upload session."""
        return f"<UploadSession(id={self.id}, status={self.status}, progress={self.progress_percentage:.1f}%)>"

    @property
    def progress_percentage(self) -> float:
        """Calculate upload progress percentage."""
        if self.file_size == 0:
            return 0.0
        return (self.bytes_uploaded / self.file_size) * 100

    @property
    def is_completed(self) -> bool:
        """Check if upload is completed."""
        return self.status == UploadStatus.COMPLETED

    @property
    def is_failed(self) -> bool:
        """Check if upload has failed."""
        return self.status == UploadStatus.FAILED

    @property
    def is_expired(self) -> bool:
        """Check if upload session has expired."""
        return self.status == UploadStatus.EXPIRED or datetime.utcnow() > self.expires_at

    @property
    def remaining_chunks(self) -> int:
        """Get number of remaining chunks to upload."""
        return self.total_chunks - self.uploaded_chunks
