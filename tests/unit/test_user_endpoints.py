"""Unit tests for user management endpoints."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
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
async def test_list_users_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test listing users as admin."""
    # Create admin user
    admin = await create_test_user(test_db_session, "admin@example.com", UserRole.ADMIN)
    
    # Create regular users
    await create_test_user(test_db_session, "user1@example.com")
    await create_test_user(test_db_session, "user2@example.com")
    
    headers = get_auth_headers(admin)
    response = test_client.get("/api/v1/users/", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 3  # admin + 2 users


@pytest.mark.unit
async def test_list_users_non_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test listing users as non-admin (should fail)."""
    user = await create_test_user(test_db_session)
    
    headers = get_auth_headers(user)
    response = test_client.get("/api/v1/users/", headers=headers)
    assert response.status_code == 403


@pytest.mark.unit
async def test_create_user_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test creating user as admin."""
    admin = await create_test_user(test_db_session, "admin@example.com", UserRole.ADMIN)
    
    user_data = {
        "email": "newuser@example.com",
        "username": "newuser",
        "password": "TestPassword123",
        "full_name": "New User",
        "role": "user"
    }
    
    headers = get_auth_headers(admin)
    response = test_client.post("/api/v1/users/", json=user_data, headers=headers)
    assert response.status_code == 201
    
    data = response.json()
    assert data["email"] == user_data["email"]
    assert data["username"] == user_data["username"]
    assert data["role"] == "user"


@pytest.mark.unit
async def test_create_user_non_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test creating user as non-admin (should fail)."""
    user = await create_test_user(test_db_session)
    
    user_data = {
        "email": "newuser@example.com",
        "username": "newuser",
        "password": "TestPassword123",
        "full_name": "New User"
    }
    
    headers = get_auth_headers(user)
    response = test_client.post("/api/v1/users/", json=user_data, headers=headers)
    assert response.status_code == 403


@pytest.mark.unit
async def test_get_user_self(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting own user profile."""
    user = await create_test_user(test_db_session)
    
    headers = get_auth_headers(user)
    response = test_client.get(f"/api/v1/users/{user.id}", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == str(user.id)
    assert data["email"] == user.email
    assert data["username"] == user.username


@pytest.mark.unit
async def test_get_user_other_non_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting other user's profile as non-admin (should fail)."""
    user1 = await create_test_user(test_db_session, "user1@example.com")
    user2 = await create_test_user(test_db_session, "user2@example.com")
    
    headers = get_auth_headers(user1)
    response = test_client.get(f"/api/v1/users/{user2.id}", headers=headers)
    assert response.status_code == 403


@pytest.mark.unit
async def test_get_user_other_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting other user's profile as admin."""
    admin = await create_test_user(test_db_session, "admin@example.com", UserRole.ADMIN)
    user = await create_test_user(test_db_session, "user@example.com")
    
    headers = get_auth_headers(admin)
    response = test_client.get(f"/api/v1/users/{user.id}", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == str(user.id)


@pytest.mark.unit
async def test_get_user_not_found(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting non-existent user."""
    admin = await create_test_user(test_db_session, "admin@example.com", UserRole.ADMIN)
    
    headers = get_auth_headers(admin)
    random_id = uuid.uuid4()
    response = test_client.get(f"/api/v1/users/{random_id}", headers=headers)
    assert response.status_code == 404


@pytest.mark.unit
async def test_update_user_self(test_client: TestClient, test_db_session: AsyncSession):
    """Test updating own user profile."""
    user = await create_test_user(test_db_session)
    
    update_data = {
        "full_name": "Updated Name",
        "bio": "Updated bio"
    }
    
    headers = get_auth_headers(user)
    response = test_client.put(f"/api/v1/users/{user.id}", json=update_data, headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["full_name"] == update_data["full_name"]
    assert data["bio"] == update_data["bio"]


@pytest.mark.unit
async def test_update_user_other_non_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test updating other user as non-admin (should fail)."""
    user1 = await create_test_user(test_db_session, "user1@example.com")
    user2 = await create_test_user(test_db_session, "user2@example.com")
    
    update_data = {"full_name": "Hacked Name"}
    
    headers = get_auth_headers(user1)
    response = test_client.put(f"/api/v1/users/{user2.id}", json=update_data, headers=headers)
    assert response.status_code == 403


@pytest.mark.unit
async def test_update_user_admin_fields_non_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test updating admin-only fields as non-admin (should be ignored)."""
    user = await create_test_user(test_db_session)
    
    update_data = {
        "full_name": "Updated Name",
        "role": "admin",  # Should be ignored
        "is_active": False,  # Should be ignored
        "is_verified": True  # Should be ignored
    }
    
    headers = get_auth_headers(user)
    response = test_client.put(f"/api/v1/users/{user.id}", json=update_data, headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["full_name"] == update_data["full_name"]
    assert data["role"] == "user"  # Should remain unchanged
    assert data["is_active"] is True  # Should remain unchanged
    assert data["is_verified"] is False  # Should remain unchanged


@pytest.mark.unit
async def test_delete_user_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test deleting user as admin."""
    admin = await create_test_user(test_db_session, "admin@example.com", UserRole.ADMIN)
    user = await create_test_user(test_db_session, "user@example.com")
    
    headers = get_auth_headers(admin)
    response = test_client.delete(f"/api/v1/users/{user.id}", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True


@pytest.mark.unit
async def test_delete_user_non_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test deleting user as non-admin (should fail)."""
    user = await create_test_user(test_db_session)
    
    headers = get_auth_headers(user)
    response = test_client.delete(f"/api/v1/users/{user.id}", headers=headers)
    assert response.status_code == 403


@pytest.mark.unit
async def test_delete_self_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test admin deleting themselves (should fail)."""
    admin = await create_test_user(test_db_session, "admin@example.com", UserRole.ADMIN)
    
    headers = get_auth_headers(admin)
    response = test_client.delete(f"/api/v1/users/{admin.id}", headers=headers)
    assert response.status_code == 400
    assert "Cannot delete your own account" in response.json()["detail"]


@pytest.mark.unit
async def test_get_user_profile(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting user profile."""
    user = await create_test_user(test_db_session)
    
    headers = get_auth_headers(user)
    response = test_client.get(f"/api/v1/users/{user.id}/profile", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == str(user.id)
    assert "total_views" in data
    assert "total_downloads" in data
    assert "featured_videos_count" in data


@pytest.mark.unit
async def test_get_user_stats(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting user statistics."""
    user = await create_test_user(test_db_session)
    
    headers = get_auth_headers(user)
    response = test_client.get(f"/api/v1/users/{user.id}/stats", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["user_id"] == str(user.id)
    assert "video_count" in data
    assert "total_views" in data
    assert "processing_jobs_count" in data


@pytest.mark.unit
async def test_get_user_stats_other_non_admin(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting other user's stats as non-admin (should fail)."""
    user1 = await create_test_user(test_db_session, "user1@example.com")
    user2 = await create_test_user(test_db_session, "user2@example.com")
    
    headers = get_auth_headers(user1)
    response = test_client.get(f"/api/v1/users/{user2.id}/stats", headers=headers)
    assert response.status_code == 403
