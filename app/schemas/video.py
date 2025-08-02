"""Video management schemas."""

from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from pydantic import Field, validator

from app.models.video import VideoStatus, VideoVisibility
from app.schemas.common import BaseEntitySchema, BaseSchema, FileInfo, S3Info


class VideoBase(BaseSchema):
    """Base video schema with common fields."""

    title: str = Field(..., min_length=1, max_length=255, description="Video title")
    description: Optional[str] = Field(None, description="Video description")
    visibility: VideoVisibility = Field(
        default=VideoVisibility.PRIVATE, description="Video visibility"
    )
    video_metadata: Optional[dict[str, Any]] = Field(
        None, description="Additional video metadata"
    )


class VideoCreate(VideoBase):
    """Schema for creating a new video."""

    filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., gt=0, description="File size in bytes")
    mime_type: str = Field(..., description="MIME type")

    @validator("mime_type")
    def validate_mime_type(cls, v):
        """Validate video MIME type."""
        allowed_types = [
            "video/mp4",
            "video/avi",
            "video/quicktime",
            "video/x-msvideo",
            "video/webm",
            "video/x-matroska",
        ]
        if v not in allowed_types:
            raise ValueError(f"Unsupported MIME type: {v}")
        return v


class VideoUpdate(BaseSchema):
    """Schema for updating video information."""

    title: Optional[str] = Field(
        None, min_length=1, max_length=255, description="Video title"
    )
    description: Optional[str] = Field(None, description="Video description")
    visibility: Optional[VideoVisibility] = Field(None, description="Video visibility")
    video_metadata: Optional[dict[str, Any]] = Field(
        None, description="Additional video metadata"
    )
    is_featured: Optional[bool] = Field(None, description="Featured status")
    is_archived: Optional[bool] = Field(None, description="Archived status")


class VideoInDB(VideoBase, BaseEntitySchema):
    """Video schema as stored in database."""

    filename: str = Field(..., description="Stored filename")
    original_filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., description="File size in bytes")
    mime_type: str = Field(..., description="MIME type")
    file_extension: str = Field(..., description="File extension")
    s3_bucket: str = Field(..., description="S3 bucket name")
    s3_key: str = Field(..., description="S3 object key")
    s3_version_id: Optional[str] = Field(None, description="S3 object version ID")
    duration_seconds: Optional[float] = Field(None, description="Video duration in seconds")
    width: Optional[int] = Field(None, description="Video width in pixels")
    height: Optional[int] = Field(None, description="Video height in pixels")
    frame_rate: Optional[float] = Field(None, description="Video frame rate")
    bitrate: Optional[int] = Field(None, description="Video bitrate")
    codec: Optional[str] = Field(None, description="Video codec")
    status: VideoStatus = Field(..., description="Processing status")
    thumbnail_s3_key: Optional[str] = Field(None, description="Thumbnail S3 key")
    thumbnail_url: Optional[str] = Field(None, description="Thumbnail URL")
    view_count: int = Field(..., description="View count")
    download_count: int = Field(..., description="Download count")
    is_featured: bool = Field(..., description="Featured status")
    is_archived: bool = Field(..., description="Archived status")
    owner_id: UUID = Field(..., description="Owner user ID")


class VideoPublic(VideoBase, BaseEntitySchema):
    """Public video schema for API responses."""

    filename: str = Field(..., description="Stored filename")
    original_filename: str = Field(..., description="Original filename")
    file_info: FileInfo = Field(..., description="File information")
    s3_info: Optional[S3Info] = Field(None, description="S3 storage information")
    duration_seconds: Optional[float] = Field(None, description="Video duration in seconds")
    duration_formatted: Optional[str] = Field(None, description="Formatted duration")
    width: Optional[int] = Field(None, description="Video width in pixels")
    height: Optional[int] = Field(None, description="Video height in pixels")
    frame_rate: Optional[float] = Field(None, description="Video frame rate")
    bitrate: Optional[int] = Field(None, description="Video bitrate")
    codec: Optional[str] = Field(None, description="Video codec")
    status: VideoStatus = Field(..., description="Processing status")
    thumbnail_url: Optional[str] = Field(None, description="Thumbnail URL")
    view_count: int = Field(..., description="View count")
    download_count: int = Field(..., description="Download count")
    is_featured: bool = Field(..., description="Featured status")
    owner: "VideoOwner" = Field(..., description="Video owner information")


class VideoOwner(BaseSchema):
    """Video owner information."""

    id: UUID = Field(..., description="Owner user ID")
    username: str = Field(..., description="Owner username")
    full_name: str = Field(..., description="Owner full name")
    avatar_url: Optional[str] = Field(None, description="Owner avatar URL")


class VideoList(BaseSchema):
    """Video list item schema."""

    id: UUID = Field(..., description="Video ID")
    title: str = Field(..., description="Video title")
    description: Optional[str] = Field(None, description="Video description")
    thumbnail_url: Optional[str] = Field(None, description="Thumbnail URL")
    duration_formatted: Optional[str] = Field(None, description="Formatted duration")
    status: VideoStatus = Field(..., description="Processing status")
    visibility: VideoVisibility = Field(..., description="Video visibility")
    view_count: int = Field(..., description="View count")
    is_featured: bool = Field(..., description="Featured status")
    owner: VideoOwner = Field(..., description="Video owner information")
    created_at: str = Field(..., description="Upload date")


class VideoUploadRequest(BaseSchema):
    """Video upload initiation request."""

    filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., gt=0, description="File size in bytes")
    mime_type: str = Field(..., description="MIME type")
    title: str = Field(..., min_length=1, max_length=255, description="Video title")
    description: Optional[str] = Field(None, description="Video description")
    visibility: VideoVisibility = Field(
        default=VideoVisibility.PRIVATE, description="Video visibility"
    )
    chunk_size: Optional[int] = Field(
        default=5242880, description="Upload chunk size in bytes (default 5MB)"
    )

    @validator("mime_type")
    def validate_mime_type(cls, v):
        """Validate video MIME type."""
        allowed_types = [
            "video/mp4",
            "video/avi",
            "video/quicktime",
            "video/x-msvideo",
            "video/webm",
            "video/x-matroska",
        ]
        if v not in allowed_types:
            raise ValueError(f"Unsupported MIME type: {v}")
        return v

    @validator("chunk_size")
    def validate_chunk_size(cls, v):
        """Validate chunk size."""
        if v < 1024 * 1024:  # 1MB minimum
            raise ValueError("Chunk size must be at least 1MB")
        if v > 100 * 1024 * 1024:  # 100MB maximum
            raise ValueError("Chunk size must not exceed 100MB")
        return v


class VideoUploadResponse(BaseSchema):
    """Video upload initiation response."""

    video_id: UUID = Field(..., description="Created video ID")
    upload_session_id: UUID = Field(..., description="Upload session ID")
    session_token: str = Field(..., description="Upload session token")
    upload_urls: list[str] = Field(..., description="Presigned upload URLs")
    expires_at: str = Field(..., description="Upload session expiration")


class VideoSearch(BaseSchema):
    """Video search parameters."""

    query: Optional[str] = Field(None, description="Search query")
    status: Optional[VideoStatus] = Field(None, description="Filter by status")
    visibility: Optional[VideoVisibility] = Field(None, description="Filter by visibility")
    owner_id: Optional[UUID] = Field(None, description="Filter by owner")
    is_featured: Optional[bool] = Field(None, description="Filter by featured status")
    created_after: Optional[str] = Field(None, description="Filter by creation date")
    created_before: Optional[str] = Field(None, description="Filter by creation date")
    min_duration: Optional[float] = Field(None, description="Minimum duration in seconds")
    max_duration: Optional[float] = Field(None, description="Maximum duration in seconds")
    tags: Optional[list[str]] = Field(None, description="Filter by tags")


class VideoStats(BaseSchema):
    """Video statistics schema."""

    video_id: UUID = Field(..., description="Video ID")
    view_count: int = Field(..., description="Total views")
    download_count: int = Field(..., description="Total downloads")
    processing_jobs_count: int = Field(..., description="Number of processing jobs")
    upload_sessions_count: int = Field(..., description="Number of upload sessions")
    file_size_mb: float = Field(..., description="File size in MB")
    storage_cost_estimate: Optional[float] = Field(
        None, description="Estimated monthly storage cost"
    )


# Forward reference resolution
VideoPublic.model_rebuild()
