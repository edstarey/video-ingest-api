"""Processing job model for tracking video processing tasks."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.video import Video


class JobType(str, Enum):
    """Processing job types."""

    TRANSCODING = "transcoding"
    THUMBNAIL_GENERATION = "thumbnail_generation"
    METADATA_EXTRACTION = "metadata_extraction"
    VIRUS_SCAN = "virus_scan"
    QUALITY_ANALYSIS = "quality_analysis"


class JobStatus(str, Enum):
    """Processing job status."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


class JobPriority(str, Enum):
    """Processing job priority levels."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class ProcessingJob(BaseModel):
    """Processing job model for tracking video processing tasks."""

    __tablename__ = "processing_jobs"

    # Job information
    job_type: Mapped[JobType] = mapped_column(
        String(50), nullable=False, index=True
    )
    status: Mapped[JobStatus] = mapped_column(
        String(20), default=JobStatus.PENDING, nullable=False, index=True
    )
    priority: Mapped[JobPriority] = mapped_column(
        String(20), default=JobPriority.NORMAL, nullable=False, index=True
    )

    # Celery task information
    celery_task_id: Mapped[Optional[str]] = mapped_column(
        String(255), unique=True, nullable=True, index=True
    )
    worker_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Progress tracking
    progress_percentage: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    current_step: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    total_steps: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Timing information
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    estimated_completion: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Retry information
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    next_retry_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Error information
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    error_details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Job configuration and results
    job_config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    job_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Resource usage tracking
    cpu_usage_percent: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    memory_usage_mb: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    processing_time_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Foreign keys
    video_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False, index=True
    )

    # Relationships
    video: Mapped[Video] = relationship("Video", back_populates="processing_jobs")

    def __repr__(self) -> str:
        """String representation of the processing job."""
        return f"<ProcessingJob(id={self.id}, type={self.job_type}, status={self.status})>"

    @property
    def is_completed(self) -> bool:
        """Check if job is completed."""
        return self.status == JobStatus.COMPLETED

    @property
    def is_failed(self) -> bool:
        """Check if job has failed."""
        return self.status == JobStatus.FAILED

    @property
    def is_running(self) -> bool:
        """Check if job is currently running."""
        return self.status == JobStatus.RUNNING

    @property
    def can_retry(self) -> bool:
        """Check if job can be retried."""
        return (
            self.status == JobStatus.FAILED
            and self.retry_count < self.max_retries
        )

    @property
    def duration_seconds(self) -> Optional[int]:
        """Get job duration in seconds."""
        if self.started_at and self.completed_at:
            return int((self.completed_at - self.started_at).total_seconds())
        return None

    @property
    def is_high_priority(self) -> bool:
        """Check if job has high or urgent priority."""
        return self.priority in (JobPriority.HIGH, JobPriority.URGENT)
