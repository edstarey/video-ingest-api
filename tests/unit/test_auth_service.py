"""Unit tests for authentication service."""

import uuid
from datetime import datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
from app.services.auth import auth_service


@pytest.mark.unit
async def test_hash_password():
    """Test password hashing."""
    password = "TestPassword123"
    hashed = auth_service.hash_password(password)
    
    assert hashed != password
    assert len(hashed) > 50  # Bcrypt hashes are long
    assert hashed.startswith("$2b$")  # Bcrypt prefix


@pytest.mark.unit
async def test_verify_password():
    """Test password verification."""
    password = "TestPassword123"
    hashed = auth_service.hash_password(password)
    
    # Correct password should verify
    assert auth_service.verify_password(password, hashed) is True
    
    # Wrong password should not verify
    assert auth_service.verify_password("WrongPassword", hashed) is False


@pytest.mark.unit
async def test_create_access_token():
    """Test access token creation."""
    data = {
        "user_id": str(uuid.uuid4()),
        "username": "testuser",
        "email": "test@example.com",
        "role": "user",
        "is_active": True,
    }
    
    token = auth_service.create_access_token(data)
    assert isinstance(token, str)
    assert len(token) > 100  # JWT tokens are long


@pytest.mark.unit
async def test_create_refresh_token():
    """Test refresh token creation."""
    data = {
        "user_id": str(uuid.uuid4()),
        "username": "testuser",
        "email": "test@example.com",
        "role": "user",
        "is_active": True,
    }
    
    token = auth_service.create_refresh_token(data)
    assert isinstance(token, str)
    assert len(token) > 100  # JWT tokens are long


@pytest.mark.unit
async def test_verify_token_valid():
    """Test verifying valid token."""
    user_id = uuid.uuid4()
    data = {
        "user_id": str(user_id),
        "username": "testuser",
        "email": "test@example.com",
        "role": "user",
        "is_active": True,
    }
    
    token = auth_service.create_access_token(data)
    token_data = auth_service.verify_token(token)
    
    assert token_data is not None
    assert token_data.user_id == user_id
    assert token_data.username == "testuser"
    assert token_data.email == "test@example.com"
    assert token_data.role == UserRole.USER
    assert token_data.is_active is True


@pytest.mark.unit
async def test_verify_token_invalid():
    """Test verifying invalid token."""
    token_data = auth_service.verify_token("invalid_token")
    assert token_data is None


@pytest.mark.unit
async def test_verify_token_wrong_type():
    """Test verifying token with wrong type."""
    data = {
        "user_id": str(uuid.uuid4()),
        "username": "testuser",
        "email": "test@example.com",
        "role": "user",
        "is_active": True,
    }
    
    # Create refresh token but verify as access token
    refresh_token = auth_service.create_refresh_token(data)
    token_data = auth_service.verify_token(refresh_token, token_type="access")
    assert token_data is None


@pytest.mark.unit
async def test_verify_token_expired():
    """Test verifying expired token."""
    data = {
        "user_id": str(uuid.uuid4()),
        "username": "testuser",
        "email": "test@example.com",
        "role": "user",
        "is_active": True,
    }
    
    # Create token with very short expiry
    expired_delta = timedelta(seconds=-1)  # Already expired
    token = auth_service.create_access_token(data, expired_delta)
    token_data = auth_service.verify_token(token)
    assert token_data is None


@pytest.mark.unit
async def test_authenticate_user_success(test_db_session: AsyncSession):
    """Test successful user authentication."""
    # Create user
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    # Authenticate with correct credentials
    authenticated_user = await auth_service.authenticate_user(
        test_db_session, "test@example.com", "TestPassword123"
    )
    
    assert authenticated_user is not None
    assert authenticated_user.id == user.id
    assert authenticated_user.email == user.email


@pytest.mark.unit
async def test_authenticate_user_wrong_email(test_db_session: AsyncSession):
    """Test authentication with wrong email."""
    authenticated_user = await auth_service.authenticate_user(
        test_db_session, "nonexistent@example.com", "TestPassword123"
    )
    assert authenticated_user is None


@pytest.mark.unit
async def test_authenticate_user_wrong_password(test_db_session: AsyncSession):
    """Test authentication with wrong password."""
    # Create user
    await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    # Authenticate with wrong password
    authenticated_user = await auth_service.authenticate_user(
        test_db_session, "test@example.com", "WrongPassword"
    )
    assert authenticated_user is None


@pytest.mark.unit
async def test_get_user_by_id(test_db_session: AsyncSession):
    """Test getting user by ID."""
    # Create user
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    # Get user by ID
    retrieved_user = await auth_service.get_user_by_id(test_db_session, user.id)
    assert retrieved_user is not None
    assert retrieved_user.id == user.id


@pytest.mark.unit
async def test_get_user_by_email(test_db_session: AsyncSession):
    """Test getting user by email."""
    # Create user
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    # Get user by email
    retrieved_user = await auth_service.get_user_by_email(test_db_session, "test@example.com")
    assert retrieved_user is not None
    assert retrieved_user.email == user.email


@pytest.mark.unit
async def test_get_user_by_username(test_db_session: AsyncSession):
    """Test getting user by username."""
    # Create user
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    # Get user by username
    retrieved_user = await auth_service.get_user_by_username(test_db_session, "testuser")
    assert retrieved_user is not None
    assert retrieved_user.username == user.username


@pytest.mark.unit
async def test_create_user(test_db_session: AsyncSession):
    """Test user creation."""
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User",
        role=UserRole.USER,
        bio="Test bio"
    )
    
    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.username == "testuser"
    assert user.full_name == "Test User"
    assert user.role == UserRole.USER
    assert user.bio == "Test bio"
    assert user.is_active is True
    assert user.is_verified is False


@pytest.mark.unit
async def test_create_token_data():
    """Test creating token data from user."""
    user = User(
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        hashed_password="hashed",
        role=UserRole.USER,
        is_active=True,
    )
    user.id = uuid.uuid4()
    
    token_data = auth_service.create_token_data(user)
    
    assert token_data["user_id"] == str(user.id)
    assert token_data["username"] == user.username
    assert token_data["email"] == user.email
    assert token_data["role"] == "user"
    assert token_data["is_active"] is True


@pytest.mark.unit
async def test_refresh_access_token(test_db_session: AsyncSession):
    """Test refreshing access token."""
    # Create user
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    # Create refresh token
    token_data = auth_service.create_token_data(user)
    refresh_token = auth_service.create_refresh_token(token_data)
    
    # Refresh access token
    new_access_token = await auth_service.refresh_access_token(refresh_token, test_db_session)
    
    assert new_access_token is not None
    assert isinstance(new_access_token, str)
    assert len(new_access_token) > 100


@pytest.mark.unit
async def test_refresh_access_token_invalid(test_db_session: AsyncSession):
    """Test refreshing with invalid token."""
    new_access_token = await auth_service.refresh_access_token("invalid_token", test_db_session)
    assert new_access_token is None


@pytest.mark.unit
async def test_is_email_taken(test_db_session: AsyncSession):
    """Test checking if email is taken."""
    # Initially not taken
    is_taken = await auth_service.is_email_taken(test_db_session, "test@example.com")
    assert is_taken is False
    
    # Create user
    await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    # Now it's taken
    is_taken = await auth_service.is_email_taken(test_db_session, "test@example.com")
    assert is_taken is True


@pytest.mark.unit
async def test_is_username_taken(test_db_session: AsyncSession):
    """Test checking if username is taken."""
    # Initially not taken
    is_taken = await auth_service.is_username_taken(test_db_session, "testuser")
    assert is_taken is False
    
    # Create user
    await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    # Now it's taken
    is_taken = await auth_service.is_username_taken(test_db_session, "testuser")
    assert is_taken is True
