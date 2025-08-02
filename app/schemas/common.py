"""Common Pydantic schemas used across the API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, Optional, TypeVar
from uuid import UUID

from pydantic import BaseModel, Field

T = TypeVar("T")


class BaseSchema(BaseModel):
    """Base schema with common configuration."""

    model_config = {"from_attributes": True}


class ErrorResponse(BaseSchema):
    """Standard error response schema."""

    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    error_code: Optional[str] = Field(None, description="Error code for client handling")


class MessageResponse(BaseSchema):
    """Standard message response schema."""

    message: str = Field(..., description="Response message")
    success: bool = Field(True, description="Operation success status")


class PaginatedResponse(BaseSchema, Generic[T]):
    """Paginated response schema."""

    items: list[T] = Field(..., description="List of items")
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    size: int = Field(..., description="Page size")
    pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_prev: bool = Field(..., description="Whether there is a previous page")


class HealthResponse(BaseSchema):
    """Health check response schema."""

    status: str = Field(..., description="Health status")
    timestamp: datetime = Field(..., description="Check timestamp")
    version: str = Field(..., description="API version")
    uptime_seconds: Optional[float] = Field(None, description="Service uptime in seconds")


class TimestampMixin(BaseSchema):
    """Mixin for created_at and updated_at timestamps."""

    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")


class UUIDMixin(BaseSchema):
    """Mixin for UUID primary key."""

    id: UUID = Field(..., description="Unique identifier")


class BaseEntitySchema(UUIDMixin, TimestampMixin):
    """Base schema for database entities."""

    pass


class FileInfo(BaseSchema):
    """File information schema."""

    filename: str = Field(..., description="Original filename")
    size: int = Field(..., description="File size in bytes")
    mime_type: str = Field(..., description="MIME type")
    extension: str = Field(..., description="File extension")


class S3Info(BaseSchema):
    """S3 storage information schema."""

    bucket: str = Field(..., description="S3 bucket name")
    key: str = Field(..., description="S3 object key")
    version_id: Optional[str] = Field(None, description="S3 object version ID")
    url: Optional[str] = Field(None, description="Public URL if available")


class ProgressInfo(BaseSchema):
    """Progress tracking information schema."""

    percentage: float = Field(..., ge=0, le=100, description="Progress percentage")
    current_step: Optional[str] = Field(None, description="Current step description")
    total_steps: Optional[int] = Field(None, description="Total number of steps")
    estimated_completion: Optional[datetime] = Field(
        None, description="Estimated completion time"
    )


class ValidationError(BaseSchema):
    """Validation error details."""

    field: str = Field(..., description="Field name with error")
    message: str = Field(..., description="Error message")
    value: Any = Field(None, description="Invalid value")


class ValidationErrorResponse(ErrorResponse):
    """Validation error response with field details."""

    validation_errors: list[ValidationError] = Field(
        ..., description="List of validation errors"
    )
