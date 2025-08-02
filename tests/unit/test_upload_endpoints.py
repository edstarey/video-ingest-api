"""Unit tests for upload management endpoints."""

import uuid
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
from app.models.upload_session import UploadSession, UploadStatus
from app.models.video import Video, VideoStatus
from app.services.auth import auth_service


async def create_test_user(db: AsyncSession, email: str = "test@example.com", role: UserRole = UserRole.USER) -> User:
    """Helper function to create a test user."""
    return await auth_service.create_user(
        db=db,
        email=email,
        username=email.split("@")[0],
        password="TestPassword123",
        full_name="Test User",
        role=role
    )


def get_auth_headers(user: User) -> dict:
    """Helper function to get authorization headers for a user."""
    token_data = auth_service.create_token_data(user)
    access_token = auth_service.create_access_token(token_data)
    return {"Authorization": f"Bearer {access_token}"}


@pytest.mark.unit
async def test_initiate_video_upload(test_client: TestClient, test_db_session: AsyncSession):
    """Test initiating a video upload."""
    user = await create_test_user(test_db_session)
    
    upload_data = {
        "title": "Test Video Upload",
        "description": "Test video description",
        "filename": "test-video.mp4",
        "file_size": 104857600,  # 100MB
        "mime_type": "video/mp4",
        "visibility": "private",
        "chunk_size": 5242880  # 5MB
    }
    
    headers = get_auth_headers(user)
    response = test_client.post("/api/v1/uploads/initiate", json=upload_data, headers=headers)
    assert response.status_code == 201
    
    data = response.json()
    assert "video_id" in data
    assert "upload_session_id" in data
    assert "session_token" in data
    assert "upload_urls" in data
    assert "expires_at" in data
    assert len(data["upload_urls"]) == 20  # 100MB / 5MB = 20 chunks


@pytest.mark.unit
async def test_initiate_upload_unauthenticated(test_client: TestClient):
    """Test initiating upload without authentication."""
    upload_data = {
        "title": "Test Video",
        "filename": "test.mp4",
        "file_size": 1000000,
        "mime_type": "video/mp4"
    }
    
    response = test_client.post("/api/v1/uploads/initiate", json=upload_data)
    assert response.status_code == 403


@pytest.mark.unit
async def test_list_upload_sessions(test_client: TestClient, test_db_session: AsyncSession):
    """Test listing user's upload sessions."""
    user = await create_test_user(test_db_session)
    
    # Create a video and upload session
    video = Video(
        title="Test Video",
        filename="test.mp4",
        original_filename="test.mp4",
        file_size=1000000,
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key="test-key",
        status=VideoStatus.UPLOADING,
        owner_id=user.id,
    )
    test_db_session.add(video)
    await test_db_session.commit()
    await test_db_session.refresh(video)
    
    upload_session = UploadSession(
        session_token="test-token",
        status=UploadStatus.IN_PROGRESS,
        filename="test.mp4",
        file_size=1000000,
        mime_type="video/mp4",
        chunk_size=1000000,
        total_chunks=1,
        s3_bucket="test-bucket",
        s3_key="test-key",
        expires_at=datetime.utcnow() + timedelta(hours=24),
        video_id=video.id,
    )
    test_db_session.add(upload_session)
    await test_db_session.commit()
    
    headers = get_auth_headers(user)
    response = test_client.get("/api/v1/uploads/sessions", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 1


@pytest.mark.unit
async def test_get_upload_session(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting upload session details."""
    user = await create_test_user(test_db_session)
    
    # Create a video and upload session
    video = Video(
        title="Test Video",
        filename="test.mp4",
        original_filename="test.mp4",
        file_size=1000000,
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key="test-key",
        status=VideoStatus.UPLOADING,
        owner_id=user.id,
    )
    test_db_session.add(video)
    await test_db_session.commit()
    await test_db_session.refresh(video)
    
    upload_session = UploadSession(
        session_token="test-token",
        status=UploadStatus.IN_PROGRESS,
        filename="test.mp4",
        file_size=1000000,
        mime_type="video/mp4",
        chunk_size=1000000,
        total_chunks=1,
        s3_bucket="test-bucket",
        s3_key="test-key",
        expires_at=datetime.utcnow() + timedelta(hours=24),
        video_id=video.id,
    )
    test_db_session.add(upload_session)
    await test_db_session.commit()
    await test_db_session.refresh(upload_session)
    
    headers = get_auth_headers(user)
    response = test_client.get(f"/api/v1/uploads/sessions/{upload_session.id}", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == str(upload_session.id)
    assert data["filename"] == "test.mp4"
    assert data["status"] == "in_progress"


@pytest.mark.unit
async def test_get_upload_session_not_found(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting non-existent upload session."""
    user = await create_test_user(test_db_session)
    
    headers = get_auth_headers(user)
    random_id = uuid.uuid4()
    response = test_client.get(f"/api/v1/uploads/sessions/{random_id}", headers=headers)
    assert response.status_code == 404


@pytest.mark.unit
async def test_complete_upload(test_client: TestClient, test_db_session: AsyncSession):
    """Test completing an upload session."""
    user = await create_test_user(test_db_session)
    
    # Create a video and upload session
    video = Video(
        title="Test Video",
        filename="test.mp4",
        original_filename="test.mp4",
        file_size=1000000,
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key="test-key",
        status=VideoStatus.UPLOADING,
        owner_id=user.id,
    )
    test_db_session.add(video)
    await test_db_session.commit()
    await test_db_session.refresh(video)
    
    upload_session = UploadSession(
        session_token="test-token",
        status=UploadStatus.IN_PROGRESS,
        filename="test.mp4",
        file_size=1000000,
        mime_type="video/mp4",
        chunk_size=1000000,
        total_chunks=1,
        uploaded_chunks=1,  # All chunks uploaded
        s3_bucket="test-bucket",
        s3_key="test-key",
        expires_at=datetime.utcnow() + timedelta(hours=24),
        video_id=video.id,
    )
    test_db_session.add(upload_session)
    await test_db_session.commit()
    await test_db_session.refresh(upload_session)
    
    complete_data = {
        "file_hash": "abc123def456",
        "metadata": {"client": "test"}
    }
    
    headers = get_auth_headers(user)
    response = test_client.post(
        f"/api/v1/uploads/sessions/{upload_session.id}/complete",
        json=complete_data,
        headers=headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["video_id"] == str(video.id)
    assert data["status"] == "completed"
    assert data["processing_started"] is True


@pytest.mark.unit
async def test_complete_upload_incomplete_chunks(test_client: TestClient, test_db_session: AsyncSession):
    """Test completing upload with incomplete chunks."""
    user = await create_test_user(test_db_session)
    
    # Create a video and upload session
    video = Video(
        title="Test Video",
        filename="test.mp4",
        original_filename="test.mp4",
        file_size=1000000,
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key="test-key",
        status=VideoStatus.UPLOADING,
        owner_id=user.id,
    )
    test_db_session.add(video)
    await test_db_session.commit()
    await test_db_session.refresh(video)
    
    upload_session = UploadSession(
        session_token="test-token",
        status=UploadStatus.IN_PROGRESS,
        filename="test.mp4",
        file_size=1000000,
        mime_type="video/mp4",
        chunk_size=500000,
        total_chunks=2,
        uploaded_chunks=1,  # Only 1 of 2 chunks uploaded
        s3_bucket="test-bucket",
        s3_key="test-key",
        expires_at=datetime.utcnow() + timedelta(hours=24),
        video_id=video.id,
    )
    test_db_session.add(upload_session)
    await test_db_session.commit()
    await test_db_session.refresh(upload_session)
    
    complete_data = {"file_hash": "abc123def456"}
    
    headers = get_auth_headers(user)
    response = test_client.post(
        f"/api/v1/uploads/sessions/{upload_session.id}/complete",
        json=complete_data,
        headers=headers
    )
    assert response.status_code == 400
    assert "Not all chunks have been uploaded" in response.json()["detail"]


@pytest.mark.unit
async def test_cancel_upload_session(test_client: TestClient, test_db_session: AsyncSession):
    """Test cancelling an upload session."""
    user = await create_test_user(test_db_session)
    
    # Create a video and upload session
    video = Video(
        title="Test Video",
        filename="test.mp4",
        original_filename="test.mp4",
        file_size=1000000,
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key="test-key",
        status=VideoStatus.UPLOADING,
        owner_id=user.id,
    )
    test_db_session.add(video)
    await test_db_session.commit()
    await test_db_session.refresh(video)
    
    upload_session = UploadSession(
        session_token="test-token",
        status=UploadStatus.IN_PROGRESS,
        filename="test.mp4",
        file_size=1000000,
        mime_type="video/mp4",
        chunk_size=1000000,
        total_chunks=1,
        s3_bucket="test-bucket",
        s3_key="test-key",
        expires_at=datetime.utcnow() + timedelta(hours=24),
        video_id=video.id,
    )
    test_db_session.add(upload_session)
    await test_db_session.commit()
    await test_db_session.refresh(upload_session)
    
    headers = get_auth_headers(user)
    response = test_client.delete(f"/api/v1/uploads/sessions/{upload_session.id}", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "cancelled" in data["message"]
