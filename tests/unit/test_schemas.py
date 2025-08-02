"""Unit tests for Pydantic schemas."""

import pytest
from pydantic import ValidationError

from app.schemas.auth import (
    LoginRequest,
    PasswordChangeRequest,
    PasswordResetConfirm,
    RegisterRequest,
)
from app.schemas.upload import (
    MultipartUploadRequest,
    UploadChunkRequest,
    UploadSessionCreate,
)
from app.schemas.user import UserCreate, UserUpdate
from app.schemas.video import VideoCreate, VideoUploadRequest


@pytest.mark.unit
def test_register_request_valid():
    """Test valid registration request."""
    data = {
        "email": "test@example.com",
        "username": "testuser",
        "password": "TestPassword123",
        "full_name": "Test User",
        "bio": "Test bio"
    }
    
    request = RegisterRequest(**data)
    assert request.email == "test@example.com"
    assert request.username == "testuser"
    assert request.password == "TestPassword123"


@pytest.mark.unit
def test_register_request_invalid_username():
    """Test registration with invalid username."""
    data = {
        "email": "test@example.com",
        "username": "test@user",  # Invalid character
        "password": "TestPassword123",
        "full_name": "Test User"
    }
    
    with pytest.raises(ValidationError) as exc_info:
        RegisterRequest(**data)
    
    assert "Username can only contain" in str(exc_info.value)


@pytest.mark.unit
def test_register_request_weak_password():
    """Test registration with weak password."""
    data = {
        "email": "test@example.com",
        "username": "testuser",
        "password": "weak",  # Too weak
        "full_name": "Test User"
    }
    
    with pytest.raises(ValidationError) as exc_info:
        RegisterRequest(**data)
    
    assert "at least 8 characters" in str(exc_info.value)


@pytest.mark.unit
def test_register_request_password_no_uppercase():
    """Test registration with password missing uppercase."""
    data = {
        "email": "test@example.com",
        "username": "testuser",
        "password": "testpassword123",  # No uppercase
        "full_name": "Test User"
    }
    
    with pytest.raises(ValidationError) as exc_info:
        RegisterRequest(**data)
    
    assert "uppercase letter" in str(exc_info.value)


@pytest.mark.unit
def test_register_request_password_no_lowercase():
    """Test registration with password missing lowercase."""
    data = {
        "email": "test@example.com",
        "username": "testuser",
        "password": "TESTPASSWORD123",  # No lowercase
        "full_name": "Test User"
    }
    
    with pytest.raises(ValidationError) as exc_info:
        RegisterRequest(**data)
    
    assert "lowercase letter" in str(exc_info.value)


@pytest.mark.unit
def test_register_request_password_no_digit():
    """Test registration with password missing digit."""
    data = {
        "email": "test@example.com",
        "username": "testuser",
        "password": "TestPassword",  # No digit
        "full_name": "Test User"
    }
    
    with pytest.raises(ValidationError) as exc_info:
        RegisterRequest(**data)
    
    assert "digit" in str(exc_info.value)


@pytest.mark.unit
def test_password_change_request_valid():
    """Test valid password change request."""
    data = {
        "current_password": "OldPassword123",
        "new_password": "NewPassword123"
    }
    
    request = PasswordChangeRequest(**data)
    assert request.current_password == "OldPassword123"
    assert request.new_password == "NewPassword123"


@pytest.mark.unit
def test_password_reset_confirm_valid():
    """Test valid password reset confirmation."""
    data = {
        "token": "reset-token-123",
        "new_password": "NewPassword123"
    }
    
    request = PasswordResetConfirm(**data)
    assert request.token == "reset-token-123"
    assert request.new_password == "NewPassword123"


@pytest.mark.unit
def test_user_create_valid():
    """Test valid user creation."""
    data = {
        "email": "test@example.com",
        "username": "testuser",
        "password": "TestPassword123",
        "full_name": "Test User",
        "role": "user"
    }
    
    user = UserCreate(**data)
    assert user.email == "test@example.com"
    assert user.username == "testuser"


@pytest.mark.unit
def test_user_update_valid():
    """Test valid user update."""
    data = {
        "full_name": "Updated Name",
        "bio": "Updated bio"
    }
    
    user = UserUpdate(**data)
    assert user.full_name == "Updated Name"
    assert user.bio == "Updated bio"


@pytest.mark.unit
def test_user_update_invalid_username():
    """Test user update with invalid username."""
    data = {
        "username": "invalid@username"  # Invalid character
    }
    
    with pytest.raises(ValidationError) as exc_info:
        UserUpdate(**data)
    
    assert "Username can only contain" in str(exc_info.value)


@pytest.mark.unit
def test_video_create_valid():
    """Test valid video creation."""
    data = {
        "title": "Test Video",
        "description": "Test description",
        "filename": "test.mp4",
        "file_size": 1000000,
        "mime_type": "video/mp4",
        "visibility": "public"
    }
    
    video = VideoCreate(**data)
    assert video.title == "Test Video"
    assert video.mime_type == "video/mp4"


@pytest.mark.unit
def test_video_create_invalid_mime_type():
    """Test video creation with invalid MIME type."""
    data = {
        "title": "Test Video",
        "filename": "test.txt",
        "file_size": 1000000,
        "mime_type": "text/plain",  # Invalid for video
        "visibility": "public"
    }
    
    with pytest.raises(ValidationError) as exc_info:
        VideoCreate(**data)
    
    assert "Unsupported MIME type" in str(exc_info.value)


@pytest.mark.unit
def test_video_upload_request_valid():
    """Test valid video upload request."""
    data = {
        "title": "Test Video",
        "filename": "test.mp4",
        "file_size": 1000000,
        "mime_type": "video/mp4",
        "chunk_size": 5242880
    }
    
    request = VideoUploadRequest(**data)
    assert request.title == "Test Video"
    assert request.chunk_size == 5242880


@pytest.mark.unit
def test_video_upload_request_invalid_chunk_size():
    """Test video upload with invalid chunk size."""
    data = {
        "title": "Test Video",
        "filename": "test.mp4",
        "file_size": 1000000,
        "mime_type": "video/mp4",
        "chunk_size": 500  # Too small
    }
    
    with pytest.raises(ValidationError) as exc_info:
        VideoUploadRequest(**data)
    
    assert "Chunk size must be at least 1MB" in str(exc_info.value)


@pytest.mark.unit
def test_video_upload_request_chunk_size_too_large():
    """Test video upload with chunk size too large."""
    data = {
        "title": "Test Video",
        "filename": "test.mp4",
        "file_size": 1000000,
        "mime_type": "video/mp4",
        "chunk_size": 200 * 1024 * 1024  # 200MB - too large
    }
    
    with pytest.raises(ValidationError) as exc_info:
        VideoUploadRequest(**data)
    
    assert "Chunk size must not exceed 100MB" in str(exc_info.value)


@pytest.mark.unit
def test_upload_session_create_valid():
    """Test valid upload session creation."""
    data = {
        "filename": "test.mp4",
        "file_size": 1000000,
        "mime_type": "video/mp4",
        "chunk_size": 5242880
    }
    
    session = UploadSessionCreate(**data)
    assert session.filename == "test.mp4"
    assert session.chunk_size == 5242880


@pytest.mark.unit
def test_upload_session_create_invalid_chunk_size():
    """Test upload session with invalid chunk size."""
    data = {
        "filename": "test.mp4",
        "file_size": 1000000,
        "mime_type": "video/mp4",
        "chunk_size": 500  # Too small
    }
    
    with pytest.raises(ValidationError) as exc_info:
        UploadSessionCreate(**data)
    
    assert "Chunk size must be at least 1MB" in str(exc_info.value)


@pytest.mark.unit
def test_upload_chunk_request_valid():
    """Test valid upload chunk request."""
    data = {
        "chunk_number": 1,
        "chunk_data": b"test data",
        "chunk_hash": "abc123"
    }
    
    request = UploadChunkRequest(**data)
    assert request.chunk_number == 1
    assert request.chunk_data == b"test data"


@pytest.mark.unit
def test_upload_chunk_request_empty_data():
    """Test upload chunk with empty data."""
    data = {
        "chunk_number": 1,
        "chunk_data": b"",  # Empty data
    }
    
    with pytest.raises(ValidationError) as exc_info:
        UploadChunkRequest(**data)
    
    assert "Chunk data cannot be empty" in str(exc_info.value)


@pytest.mark.unit
def test_multipart_upload_request_valid():
    """Test valid multipart upload request."""
    data = {
        "filename": "test.mp4",
        "content_type": "video/mp4",
        "file_size": 1000000,
        "chunk_size": 5242880
    }
    
    request = MultipartUploadRequest(**data)
    assert request.filename == "test.mp4"
    assert request.chunk_size == 5242880


@pytest.mark.unit
def test_multipart_upload_request_invalid_chunk_size():
    """Test multipart upload with invalid chunk size."""
    data = {
        "filename": "test.mp4",
        "content_type": "video/mp4",
        "file_size": 1000000,
        "chunk_size": 500  # Too small
    }
    
    with pytest.raises(ValidationError) as exc_info:
        MultipartUploadRequest(**data)
    
    assert "Chunk size must be at least 1MB" in str(exc_info.value)
