"""Unit tests for video management endpoints."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
from app.models.video import Video, VideoStatus, VideoVisibility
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


async def create_test_video(db: AsyncSession, owner: User, title: str = "Test Video") -> Video:
    """Helper function to create a test video."""
    video = Video(
        title=title,
        description="Test video description",
        filename="test-video.mp4",
        original_filename="Test Video.mp4",
        file_size=104857600,  # 100MB
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key=f"videos/{owner.id}/test-video.mp4",
        status=VideoStatus.PROCESSED,
        visibility=VideoVisibility.PUBLIC,
        owner_id=owner.id,
    )
    db.add(video)
    await db.commit()
    await db.refresh(video)
    return video


@pytest.mark.unit
async def test_list_videos_public(test_client: TestClient, test_db_session: AsyncSession):
    """Test listing public videos without authentication."""
    # Create user and public video
    user = await create_test_user(test_db_session)
    await create_test_video(test_db_session, user, "Public Video")
    
    response = test_client.get("/api/v1/videos/")
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 1
    assert data["items"][0]["title"] == "Public Video"


@pytest.mark.unit
async def test_list_videos_authenticated(test_client: TestClient, test_db_session: AsyncSession):
    """Test listing videos as authenticated user."""
    user = await create_test_user(test_db_session)
    
    # Create public video
    public_video = await create_test_video(test_db_session, user, "Public Video")
    
    # Create private video
    private_video = Video(
        title="Private Video",
        description="Private video description",
        filename="private-video.mp4",
        original_filename="Private Video.mp4",
        file_size=52428800,
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key=f"videos/{user.id}/private-video.mp4",
        status=VideoStatus.PROCESSED,
        visibility=VideoVisibility.PRIVATE,
        owner_id=user.id,
    )
    test_db_session.add(private_video)
    await test_db_session.commit()
    
    headers = get_auth_headers(user)
    response = test_client.get("/api/v1/videos/", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert len(data["items"]) >= 2  # Should see both public and own private videos


@pytest.mark.unit
async def test_create_video(test_client: TestClient, test_db_session: AsyncSession):
    """Test creating a video."""
    user = await create_test_user(test_db_session)
    
    video_data = {
        "title": "New Video",
        "description": "New video description",
        "filename": "new-video.mp4",
        "file_size": 104857600,
        "mime_type": "video/mp4",
        "visibility": "private"
    }
    
    headers = get_auth_headers(user)
    response = test_client.post("/api/v1/videos/", json=video_data, headers=headers)
    assert response.status_code == 201
    
    data = response.json()
    assert data["title"] == video_data["title"]
    assert data["status"] == "uploading"
    assert data["visibility"] == "private"
    assert data["owner"]["id"] == str(user.id)


@pytest.mark.unit
async def test_create_video_unauthenticated(test_client: TestClient):
    """Test creating video without authentication."""
    video_data = {
        "title": "New Video",
        "filename": "new-video.mp4",
        "file_size": 104857600,
        "mime_type": "video/mp4"
    }

    response = test_client.post("/api/v1/videos/", json=video_data)
    # Should return 403 because the dependency raises HTTPException with 403
    assert response.status_code == 403


@pytest.mark.unit
async def test_get_video_public(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting public video without authentication."""
    user = await create_test_user(test_db_session)
    video = await create_test_video(test_db_session, user)
    
    response = test_client.get(f"/api/v1/videos/{video.id}")
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == str(video.id)
    assert data["title"] == video.title


@pytest.mark.unit
async def test_get_video_private_owner(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting private video as owner."""
    user = await create_test_user(test_db_session)
    
    # Create private video
    video = Video(
        title="Private Video",
        filename="private-video.mp4",
        original_filename="Private Video.mp4",
        file_size=52428800,
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key=f"videos/{user.id}/private-video.mp4",
        status=VideoStatus.PROCESSED,
        visibility=VideoVisibility.PRIVATE,
        owner_id=user.id,
    )
    test_db_session.add(video)
    await test_db_session.commit()
    await test_db_session.refresh(video)
    
    headers = get_auth_headers(user)
    response = test_client.get(f"/api/v1/videos/{video.id}", headers=headers)
    assert response.status_code == 200


@pytest.mark.unit
async def test_get_video_private_non_owner(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting private video as non-owner (should fail)."""
    user1 = await create_test_user(test_db_session, "user1@example.com")
    user2 = await create_test_user(test_db_session, "user2@example.com")
    
    # Create private video owned by user1
    video = Video(
        title="Private Video",
        filename="private-video.mp4",
        original_filename="Private Video.mp4",
        file_size=52428800,
        mime_type="video/mp4",
        file_extension="mp4",
        s3_bucket="test-bucket",
        s3_key=f"videos/{user1.id}/private-video.mp4",
        status=VideoStatus.PROCESSED,
        visibility=VideoVisibility.PRIVATE,
        owner_id=user1.id,
    )
    test_db_session.add(video)
    await test_db_session.commit()
    await test_db_session.refresh(video)
    
    headers = get_auth_headers(user2)
    response = test_client.get(f"/api/v1/videos/{video.id}", headers=headers)
    assert response.status_code == 403


@pytest.mark.unit
async def test_get_video_not_found(test_client: TestClient):
    """Test getting non-existent video."""
    random_id = uuid.uuid4()
    response = test_client.get(f"/api/v1/videos/{random_id}")
    assert response.status_code == 404


@pytest.mark.unit
async def test_update_video_owner(test_client: TestClient, test_db_session: AsyncSession):
    """Test updating video as owner."""
    user = await create_test_user(test_db_session)
    video = await create_test_video(test_db_session, user)
    
    update_data = {
        "title": "Updated Video Title",
        "description": "Updated description",
        "visibility": "private"
    }
    
    headers = get_auth_headers(user)
    response = test_client.put(f"/api/v1/videos/{video.id}", json=update_data, headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["title"] == update_data["title"]
    assert data["description"] == update_data["description"]
    assert data["visibility"] == update_data["visibility"]


@pytest.mark.unit
async def test_update_video_non_owner(test_client: TestClient, test_db_session: AsyncSession):
    """Test updating video as non-owner (should fail)."""
    user1 = await create_test_user(test_db_session, "user1@example.com")
    user2 = await create_test_user(test_db_session, "user2@example.com")
    video = await create_test_video(test_db_session, user1)
    
    update_data = {"title": "Hacked Title"}
    
    headers = get_auth_headers(user2)
    response = test_client.put(f"/api/v1/videos/{video.id}", json=update_data, headers=headers)
    assert response.status_code == 403


@pytest.mark.unit
async def test_delete_video_owner(test_client: TestClient, test_db_session: AsyncSession):
    """Test deleting video as owner."""
    user = await create_test_user(test_db_session)
    video = await create_test_video(test_db_session, user)
    
    headers = get_auth_headers(user)
    response = test_client.delete(f"/api/v1/videos/{video.id}", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True


@pytest.mark.unit
async def test_delete_video_non_owner(test_client: TestClient, test_db_session: AsyncSession):
    """Test deleting video as non-owner (should fail)."""
    user1 = await create_test_user(test_db_session, "user1@example.com")
    user2 = await create_test_user(test_db_session, "user2@example.com")
    video = await create_test_video(test_db_session, user1)
    
    headers = get_auth_headers(user2)
    response = test_client.delete(f"/api/v1/videos/{video.id}", headers=headers)
    assert response.status_code == 403


@pytest.mark.unit
async def test_get_video_stats_owner(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting video statistics as owner."""
    user = await create_test_user(test_db_session)
    video = await create_test_video(test_db_session, user)
    
    headers = get_auth_headers(user)
    response = test_client.get(f"/api/v1/videos/{video.id}/stats", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["video_id"] == str(video.id)
    assert "view_count" in data
    assert "download_count" in data


@pytest.mark.unit
async def test_download_video_public(test_client: TestClient, test_db_session: AsyncSession):
    """Test downloading public video."""
    user = await create_test_user(test_db_session)
    video = await create_test_video(test_db_session, user)
    
    response = test_client.post(f"/api/v1/videos/{video.id}/download")
    assert response.status_code == 200
    
    data = response.json()
    assert "download_url" in data
    assert "expires_in" in data
    assert "filename" in data


@pytest.mark.unit
async def test_feature_video_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test featuring video as admin."""
    admin = await create_test_user(test_db_session, "admin@example.com", UserRole.ADMIN)
    user = await create_test_user(test_db_session, "user@example.com")
    video = await create_test_video(test_db_session, user)
    
    headers = get_auth_headers(admin)
    response = test_client.post(f"/api/v1/videos/{video.id}/feature", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True


@pytest.mark.unit
async def test_feature_video_non_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test featuring video as non-admin (should fail)."""
    user = await create_test_user(test_db_session)
    video = await create_test_video(test_db_session, user)
    
    headers = get_auth_headers(user)
    response = test_client.post(f"/api/v1/videos/{video.id}/feature", headers=headers)
    assert response.status_code == 403
