"""File upload and session management schemas."""

from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from pydantic import Field, validator

from app.models.upload_session import UploadStatus
from app.schemas.common import BaseEntitySchema, BaseSchema, ProgressInfo


class UploadSessionBase(BaseSchema):
    """Base upload session schema."""

    filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., gt=0, description="File size in bytes")
    mime_type: str = Field(..., description="MIME type")
    chunk_size: int = Field(..., description="Upload chunk size in bytes")


class UploadSessionCreate(UploadSessionBase):
    """Schema for creating an upload session."""

    video_id: Optional[UUID] = Field(None, description="Associated video ID")
    expires_in_hours: int = Field(
        default=24, ge=1, le=168, description="Session expiration in hours"
    )

    @validator("chunk_size")
    def validate_chunk_size(cls, v):
        """Validate chunk size."""
        if v < 1024 * 1024:  # 1MB minimum
            raise ValueError("Chunk size must be at least 1MB")
        if v > 100 * 1024 * 1024:  # 100MB maximum
            raise ValueError("Chunk size must not exceed 100MB")
        return v


class UploadSessionResponse(UploadSessionBase, BaseEntitySchema):
    """Upload session response schema."""

    session_token: str = Field(..., description="Upload session token")
    status: UploadStatus = Field(..., description="Upload session status")
    total_chunks: int = Field(..., description="Total number of chunks")
    uploaded_chunks: int = Field(..., description="Number of uploaded chunks")
    bytes_uploaded: int = Field(..., description="Bytes uploaded so far")
    progress: ProgressInfo = Field(..., description="Upload progress information")
    s3_bucket: str = Field(..., description="S3 bucket name")
    s3_key: str = Field(..., description="S3 object key")
    s3_upload_id: Optional[str] = Field(None, description="S3 multipart upload ID")
    expires_at: str = Field(..., description="Session expiration timestamp")
    video_id: Optional[UUID] = Field(None, description="Associated video ID")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class UploadChunkRequest(BaseSchema):
    """Upload chunk request schema."""

    chunk_number: int = Field(..., ge=1, description="Chunk number (1-based)")
    chunk_data: bytes = Field(..., description="Chunk data")
    chunk_hash: Optional[str] = Field(None, description="Chunk MD5 hash for verification")

    @validator("chunk_data")
    def validate_chunk_data(cls, v):
        """Validate chunk data size."""
        if len(v) == 0:
            raise ValueError("Chunk data cannot be empty")
        if len(v) > 100 * 1024 * 1024:  # 100MB maximum
            raise ValueError("Chunk size cannot exceed 100MB")
        return v


class UploadChunkResponse(BaseSchema):
    """Upload chunk response schema."""

    chunk_number: int = Field(..., description="Uploaded chunk number")
    etag: str = Field(..., description="S3 ETag for the chunk")
    bytes_uploaded: int = Field(..., description="Total bytes uploaded so far")
    progress_percentage: float = Field(..., description="Upload progress percentage")
    remaining_chunks: int = Field(..., description="Number of remaining chunks")


class UploadCompleteRequest(BaseSchema):
    """Upload completion request schema."""

    file_hash: Optional[str] = Field(None, description="Complete file hash for verification")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class UploadCompleteResponse(BaseSchema):
    """Upload completion response schema."""

    video_id: UUID = Field(..., description="Associated video ID")
    upload_session_id: UUID = Field(..., description="Upload session ID")
    status: UploadStatus = Field(..., description="Final upload status")
    file_url: Optional[str] = Field(None, description="File URL if available")
    processing_started: bool = Field(..., description="Whether processing has started")
    estimated_processing_time: Optional[int] = Field(
        None, description="Estimated processing time in seconds"
    )


class PresignedUrlRequest(BaseSchema):
    """Presigned URL request schema."""

    filename: str = Field(..., description="Filename for the upload")
    content_type: str = Field(..., description="Content type")
    expires_in: int = Field(
        default=3600, ge=60, le=86400, description="URL expiration in seconds"
    )


class PresignedUrlResponse(BaseSchema):
    """Presigned URL response schema."""

    upload_url: str = Field(..., description="Presigned upload URL")
    download_url: str = Field(..., description="Presigned download URL")
    expires_at: str = Field(..., description="URL expiration timestamp")
    fields: Optional[dict[str, str]] = Field(None, description="Additional form fields")


class MultipartUploadRequest(BaseSchema):
    """Multipart upload initiation request."""

    filename: str = Field(..., description="Filename")
    content_type: str = Field(..., description="Content type")
    file_size: int = Field(..., gt=0, description="Total file size")
    chunk_size: int = Field(
        default=5242880, description="Chunk size in bytes (default 5MB)"
    )

    @validator("chunk_size")
    def validate_chunk_size(cls, v):
        """Validate chunk size."""
        if v < 1024 * 1024:  # 1MB minimum
            raise ValueError("Chunk size must be at least 1MB")
        if v > 100 * 1024 * 1024:  # 100MB maximum
            raise ValueError("Chunk size must not exceed 100MB")
        return v


class MultipartUploadResponse(BaseSchema):
    """Multipart upload initiation response."""

    upload_id: str = Field(..., description="Multipart upload ID")
    upload_urls: list[str] = Field(..., description="Presigned URLs for each chunk")
    total_chunks: int = Field(..., description="Total number of chunks")
    expires_at: str = Field(..., description="URLs expiration timestamp")


class UploadProgress(BaseSchema):
    """Upload progress tracking schema."""

    session_id: UUID = Field(..., description="Upload session ID")
    total_size: int = Field(..., description="Total file size")
    uploaded_size: int = Field(..., description="Uploaded size")
    progress_percentage: float = Field(..., description="Progress percentage")
    upload_speed_mbps: Optional[float] = Field(None, description="Upload speed in Mbps")
    eta_seconds: Optional[int] = Field(None, description="Estimated time to completion")
    status: UploadStatus = Field(..., description="Upload status")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class UploadSessionList(BaseSchema):
    """Upload session list item schema."""

    id: UUID = Field(..., description="Session ID")
    filename: str = Field(..., description="Filename")
    file_size: int = Field(..., description="File size in bytes")
    status: UploadStatus = Field(..., description="Upload status")
    progress_percentage: float = Field(..., description="Progress percentage")
    created_at: str = Field(..., description="Session creation time")
    expires_at: str = Field(..., description="Session expiration time")
    video_id: Optional[UUID] = Field(None, description="Associated video ID")


class UploadSessionSearch(BaseSchema):
    """Upload session search parameters."""

    status: Optional[UploadStatus] = Field(None, description="Filter by status")
    video_id: Optional[UUID] = Field(None, description="Filter by video ID")
    created_after: Optional[str] = Field(None, description="Filter by creation date")
    created_before: Optional[str] = Field(None, description="Filter by creation date")
    expires_after: Optional[str] = Field(None, description="Filter by expiration date")
    expires_before: Optional[str] = Field(None, description="Filter by expiration date")
