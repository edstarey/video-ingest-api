"""Pydantic schemas for API request/response models."""

# Import all schemas
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenData,
    UserResponse,
)
from app.schemas.common import (
    ErrorResponse,
    MessageResponse,
    PaginatedResponse,
    HealthResponse,
)
from app.schemas.upload import (
    UploadSessionCreate,
    UploadSessionResponse,
    UploadChunkRequest,
    UploadCompleteRequest,
    PresignedUrlRequest,
    PresignedUrlResponse,
)
from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserInDB,
    UserPublic,
    UserProfile,
)
from app.schemas.video import (
    VideoCreate,
    VideoUpdate,
    VideoInDB,
    VideoPublic,
    VideoList,
    VideoUploadRequest,
    VideoUploadResponse,
)

__all__ = [
    # Auth schemas
    "LoginRequest",
    "LoginResponse",
    "RefreshTokenRequest",
    "RegisterRequest",
    "TokenData",
    "UserResponse",
    # User schemas
    "UserCreate",
    "UserUpdate",
    "UserInDB",
    "UserPublic",
    "UserProfile",
    # Video schemas
    "VideoCreate",
    "VideoUpdate",
    "VideoInDB",
    "VideoPublic",
    "VideoList",
    "VideoUploadRequest",
    "VideoUploadResponse",
    # Upload schemas
    "UploadSessionCreate",
    "UploadSessionResponse",
    "UploadChunkRequest",
    "UploadCompleteRequest",
    "PresignedUrlRequest",
    "PresignedUrlResponse",
    # Common schemas
    "ErrorResponse",
    "MessageResponse",
    "PaginatedResponse",
    "HealthResponse",
]
