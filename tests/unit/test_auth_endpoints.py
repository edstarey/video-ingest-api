"""Unit tests for authentication endpoints."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
from app.services.auth import auth_service


@pytest.mark.unit
async def test_register_user(test_client: TestClient, test_db_session: AsyncSession):
    """Test user registration."""
    user_data = {
        "email": "test@example.com",
        "username": "testuser",
        "password": "TestPassword123",
        "full_name": "Test User",
        "bio": "Test bio"
    }
    
    response = test_client.post("/api/v1/auth/register", json=user_data)
    assert response.status_code == 201
    
    data = response.json()
    assert data["email"] == user_data["email"]
    assert data["username"] == user_data["username"]
    assert data["full_name"] == user_data["full_name"]
    assert data["role"] == "user"
    assert data["is_active"] is True
    assert data["is_verified"] is False
    assert "id" in data
    assert "created_at" in data


@pytest.mark.unit
async def test_register_duplicate_email(test_client: TestClient, test_db_session: AsyncSession):
    """Test registration with duplicate email."""
    # Create first user
    user_data = {
        "email": "test@example.com",
        "username": "testuser1",
        "password": "TestPassword123",
        "full_name": "Test User 1"
    }
    response = test_client.post("/api/v1/auth/register", json=user_data)
    assert response.status_code == 201
    
    # Try to create second user with same email
    user_data2 = {
        "email": "test@example.com",
        "username": "testuser2",
        "password": "TestPassword123",
        "full_name": "Test User 2"
    }
    response = test_client.post("/api/v1/auth/register", json=user_data2)
    assert response.status_code == 400
    assert "Email already registered" in response.json()["detail"]


@pytest.mark.unit
async def test_register_duplicate_username(test_client: TestClient, test_db_session: AsyncSession):
    """Test registration with duplicate username."""
    # Create first user
    user_data = {
        "email": "test1@example.com",
        "username": "testuser",
        "password": "TestPassword123",
        "full_name": "Test User 1"
    }
    response = test_client.post("/api/v1/auth/register", json=user_data)
    assert response.status_code == 201
    
    # Try to create second user with same username
    user_data2 = {
        "email": "test2@example.com",
        "username": "testuser",
        "password": "TestPassword123",
        "full_name": "Test User 2"
    }
    response = test_client.post("/api/v1/auth/register", json=user_data2)
    assert response.status_code == 400
    assert "Username already taken" in response.json()["detail"]


@pytest.mark.unit
async def test_login_success(test_client: TestClient, test_db_session: AsyncSession):
    """Test successful login."""
    # Create user first
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    login_data = {
        "email": "test@example.com",
        "password": "TestPassword123"
    }
    
    response = test_client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 200
    
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert "expires_in" in data
    assert "user" in data
    assert data["user"]["email"] == user.email


@pytest.mark.unit
async def test_login_invalid_credentials(test_client: TestClient, test_db_session: AsyncSession):
    """Test login with invalid credentials."""
    login_data = {
        "email": "nonexistent@example.com",
        "password": "WrongPassword123"
    }
    
    response = test_client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 401
    assert "Incorrect email or password" in response.json()["detail"]


@pytest.mark.unit
async def test_login_inactive_user(test_client: TestClient, test_db_session: AsyncSession):
    """Test login with inactive user."""
    # Create inactive user
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    user.is_active = False
    await test_db_session.commit()
    
    login_data = {
        "email": "test@example.com",
        "password": "TestPassword123"
    }
    
    response = test_client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 400
    assert "Inactive user account" in response.json()["detail"]


@pytest.mark.unit
async def test_get_current_user(test_client: TestClient, test_db_session: AsyncSession):
    """Test getting current user information."""
    # Create user and get token
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    token_data = auth_service.create_token_data(user)
    access_token = auth_service.create_access_token(token_data)
    
    headers = {"Authorization": f"Bearer {access_token}"}
    response = test_client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["email"] == user.email
    assert data["username"] == user.username
    assert data["full_name"] == user.full_name


@pytest.mark.unit
async def test_get_current_user_invalid_token(test_client: TestClient):
    """Test getting current user with invalid token."""
    headers = {"Authorization": "Bearer invalid_token"}
    response = test_client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 401


@pytest.mark.unit
async def test_refresh_token(test_client: TestClient, test_db_session: AsyncSession):
    """Test refreshing access token."""
    # Create user and get tokens
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    token_data = auth_service.create_token_data(user)
    refresh_token = auth_service.create_refresh_token(token_data)
    
    refresh_data = {"refresh_token": refresh_token}
    response = test_client.post("/api/v1/auth/refresh", json=refresh_data)
    assert response.status_code == 200
    
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert "expires_in" in data


@pytest.mark.unit
async def test_refresh_token_invalid(test_client: TestClient):
    """Test refreshing with invalid token."""
    refresh_data = {"refresh_token": "invalid_token"}
    response = test_client.post("/api/v1/auth/refresh", json=refresh_data)
    assert response.status_code == 401


@pytest.mark.unit
async def test_logout(test_client: TestClient, test_db_session: AsyncSession):
    """Test user logout."""
    # Create user and get token
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    token_data = auth_service.create_token_data(user)
    access_token = auth_service.create_access_token(token_data)
    
    headers = {"Authorization": f"Bearer {access_token}"}
    response = test_client.post("/api/v1/auth/logout", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "logged out" in data["message"]


@pytest.mark.unit
async def test_verify_token(test_client: TestClient, test_db_session: AsyncSession):
    """Test token verification."""
    # Create user and get token
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    token_data = auth_service.create_token_data(user)
    access_token = auth_service.create_access_token(token_data)
    
    headers = {"Authorization": f"Bearer {access_token}"}
    response = test_client.post("/api/v1/auth/verify-token", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["valid"] is True
    assert data["username"] == user.username
    assert data["role"] == (user.role.value if hasattr(user.role, 'value') else user.role)
