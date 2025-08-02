"""Application configuration management."""

from __future__ import annotations

import secrets
from functools import lru_cache
from typing import Any, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    environment: str = Field(default="development", description="Environment name")
    debug: bool = Field(default=False, description="Debug mode")
    log_level: str = Field(default="INFO", description="Logging level")

    # Security
    secret_key: str = Field(
        default_factory=lambda: secrets.token_urlsafe(32),
        description="Secret key for JWT tokens",
    )
    access_token_expire_minutes: int = Field(
        default=30, description="Access token expiration in minutes"
    )
    refresh_token_expire_days: int = Field(
        default=7, description="Refresh token expiration in days"
    )

    # Redis/Celery
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis URL for Celery")

    # AWS S3
    aws_access_key_id: str = Field(default="", description="AWS Access Key ID")
    aws_secret_access_key: str = Field(default="", description="AWS Secret Access Key")
    aws_region: str = Field(default="us-east-1", description="AWS Region")
    s3_bucket_name: str = Field(default="video-ingest-bucket", description="S3 bucket name")

    # Video Processing
    ffmpeg_path: Optional[str] = Field(default=None, description="Path to FFmpeg binary")
    ffprobe_path: Optional[str] = Field(default=None, description="Path to FFprobe binary")
    max_video_size_mb: int = Field(default=1000, description="Maximum video size in MB")
    allowed_video_formats: list[str] = Field(
        default=["mp4", "avi", "mov", "mkv", "webm"],
        description="Allowed video formats"
    )

    # Notifications
    smtp_enabled: bool = Field(default=False, description="Enable SMTP email notifications")
    smtp_host: str = Field(default="", description="SMTP host")
    smtp_port: int = Field(default=587, description="SMTP port")
    smtp_username: str = Field(default="", description="SMTP username")
    smtp_password: str = Field(default="", description="SMTP password")
    smtp_use_tls: bool = Field(default=True, description="Use TLS for SMTP")

    # Webhooks
    webhook_url: Optional[str] = Field(default=None, description="Webhook URL for notifications")
    webhook_secret: Optional[str] = Field(default=None, description="Webhook secret for signatures")

    # CORS
    cors_origins: list[str] = Field(
        default=["http://localhost:3000"], description="Allowed CORS origins"
    )
    allowed_hosts: list[str] = Field(
        default=["localhost", "127.0.0.1"], description="Allowed hosts"
    )

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:password@localhost:5432/video_ingest",
        description="Database connection URL",
    )
    database_pool_size: int = Field(default=10, description="Database pool size")
    database_max_overflow: int = Field(default=20, description="Database max overflow")

    # AWS
    aws_access_key_id: Optional[str] = Field(default=None, description="AWS access key")
    aws_secret_access_key: Optional[str] = Field(
        default=None, description="AWS secret key"
    )
    aws_region: str = Field(default="us-east-1", description="AWS region")
    s3_bucket_name: str = Field(
        default="video-storage-bucket", description="S3 bucket name"
    )
    s3_presigned_url_expire_seconds: int = Field(
        default=3600, description="S3 presigned URL expiration in seconds"
    )

    # Celery
    celery_broker_url: str = Field(
        default="redis://localhost:6379/0", description="Celery broker URL"
    )
    celery_result_backend: str = Field(
        default="redis://localhost:6379/0", description="Celery result backend URL"
    )

    # File upload limits
    max_file_size_mb: int = Field(default=500, description="Maximum file size in MB")
    allowed_video_formats: list[str] = Field(
        default=["mp4", "avi", "mov", "mkv", "webm"],
        description="Allowed video file formats",
    )

    # Rate limiting
    rate_limit_requests_per_minute: int = Field(
        default=60, description="Rate limit requests per minute"
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Any) -> list[str]:
        """Parse CORS origins from string or list."""
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    @field_validator("allowed_hosts", mode="before")
    @classmethod
    def assemble_allowed_hosts(cls, v: Any) -> list[str]:
        """Parse allowed hosts from string or list."""
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    @property
    def max_file_size_bytes(self) -> int:
        """Get maximum file size in bytes."""
        return self.max_file_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
