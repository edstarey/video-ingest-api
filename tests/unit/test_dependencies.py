"""Unit tests for API dependencies."""

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.api.dependencies import (
    RequireOwnershipOrAdmin,
    RequirePermissions,
    create_pagination_params,
    get_current_active_user,
    get_current_admin_user,
    get_current_user,
    get_current_verified_user,
    get_optional_current_user,
    get_pagination_params,
)
from app.models.user import User, UserRole
from app.services.auth import auth_service


@pytest.mark.unit
def test_create_pagination_params_valid():
    """Test creating valid pagination parameters."""
    params = create_pagination_params(page=2, size=10)
    
    assert params["page"] == 2
    assert params["size"] == 10
    assert params["skip"] == 10  # (2-1) * 10
    assert params["limit"] == 10


@pytest.mark.unit
def test_create_pagination_params_invalid_page():
    """Test creating pagination with invalid page."""
    with pytest.raises(HTTPException) as exc_info:
        create_pagination_params(page=0, size=10)
    
    assert exc_info.value.status_code == 400
    assert "Page must be greater than 0" in str(exc_info.value.detail)


@pytest.mark.unit
def test_create_pagination_params_invalid_size():
    """Test creating pagination with invalid size."""
    with pytest.raises(HTTPException) as exc_info:
        create_pagination_params(page=1, size=0)
    
    assert exc_info.value.status_code == 400
    assert "Size must be greater than 0" in str(exc_info.value.detail)


@pytest.mark.unit
def test_create_pagination_params_size_too_large():
    """Test creating pagination with size too large."""
    with pytest.raises(HTTPException) as exc_info:
        create_pagination_params(page=1, size=200, max_size=100)
    
    assert exc_info.value.status_code == 400
    assert "Size must not exceed 100" in str(exc_info.value.detail)


@pytest.mark.unit
async def test_get_pagination_params():
    """Test get pagination params dependency."""
    params = await get_pagination_params(page=3, size=15)
    
    assert params["page"] == 3
    assert params["size"] == 15
    assert params["skip"] == 30  # (3-1) * 15
    assert params["limit"] == 15


@pytest.mark.unit
def test_require_permissions_valid():
    """Test RequirePermissions with valid role."""
    user = User(
        email="admin@example.com",
        username="admin",
        full_name="Admin User",
        hashed_password="hashed",
        role=UserRole.ADMIN,
        is_active=True,
    )
    
    require_admin = RequirePermissions(UserRole.ADMIN)
    result = require_admin(user)
    assert result == user


@pytest.mark.unit
def test_require_permissions_invalid():
    """Test RequirePermissions with invalid role."""
    user = User(
        email="user@example.com",
        username="user",
        full_name="Regular User",
        hashed_password="hashed",
        role=UserRole.USER,
        is_active=True,
    )
    
    require_admin = RequirePermissions(UserRole.ADMIN)
    with pytest.raises(HTTPException) as exc_info:
        require_admin(user)
    
    assert exc_info.value.status_code == 403
    assert "Not enough permissions" in str(exc_info.value.detail)


@pytest.mark.unit
def test_require_ownership_or_admin_owner():
    """Test RequireOwnershipOrAdmin with owner."""
    user = User(
        email="user@example.com",
        username="user",
        full_name="User",
        hashed_password="hashed",
        role=UserRole.USER,
        is_active=True,
    )
    user.id = "user-id-123"
    
    require_ownership = RequireOwnershipOrAdmin()
    check_ownership = require_ownership(user)
    
    # Create a mock resource with owner_id
    class MockResource:
        def __init__(self, owner_id):
            self.owner_id = owner_id
    
    resource = MockResource("user-id-123")
    assert check_ownership(resource) is True


@pytest.mark.unit
def test_require_ownership_or_admin_admin():
    """Test RequireOwnershipOrAdmin with admin."""
    admin = User(
        email="admin@example.com",
        username="admin",
        full_name="Admin",
        hashed_password="hashed",
        role=UserRole.ADMIN,
        is_active=True,
    )
    admin.id = "admin-id-123"
    
    require_ownership = RequireOwnershipOrAdmin()
    check_ownership = require_ownership(admin)
    
    # Create a mock resource with different owner_id
    class MockResource:
        def __init__(self, owner_id):
            self.owner_id = owner_id
    
    resource = MockResource("other-user-id")
    assert check_ownership(resource) is True  # Admin can access any resource


@pytest.mark.unit
def test_require_ownership_or_admin_not_owner():
    """Test RequireOwnershipOrAdmin with non-owner."""
    user = User(
        email="user@example.com",
        username="user",
        full_name="User",
        hashed_password="hashed",
        role=UserRole.USER,
        is_active=True,
    )
    user.id = "user-id-123"
    
    require_ownership = RequireOwnershipOrAdmin()
    check_ownership = require_ownership(user)
    
    # Create a mock resource with different owner_id
    class MockResource:
        def __init__(self, owner_id):
            self.owner_id = owner_id
    
    resource = MockResource("other-user-id")
    assert check_ownership(resource) is False


@pytest.mark.unit
def test_require_ownership_custom_field():
    """Test RequireOwnershipOrAdmin with custom field."""
    user = User(
        email="user@example.com",
        username="user",
        full_name="User",
        hashed_password="hashed",
        role=UserRole.USER,
        is_active=True,
    )
    user.id = "user-id-123"
    
    require_ownership = RequireOwnershipOrAdmin("creator_id")
    check_ownership = require_ownership(user)
    
    # Create a mock resource with creator_id field
    class MockResource:
        def __init__(self, creator_id):
            self.creator_id = creator_id
    
    resource = MockResource("user-id-123")
    assert check_ownership(resource) is True


@pytest.mark.unit
async def test_get_current_user_valid_token(test_db_session):
    """Test getting current user with valid token."""
    # Create user
    user = await auth_service.create_user(
        db=test_db_session,
        email="test@example.com",
        username="testuser",
        password="TestPassword123",
        full_name="Test User"
    )
    
    # Create token
    token_data = auth_service.create_token_data(user)
    access_token = auth_service.create_access_token(token_data)
    
    # Create credentials
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=access_token)
    
    # Get current user
    current_user = await get_current_user(credentials, test_db_session)
    assert current_user.id == user.id
    assert current_user.email == user.email


@pytest.mark.unit
async def test_get_current_user_invalid_token(test_db_session):
    """Test getting current user with invalid token."""
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid_token")
    
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(credentials, test_db_session)
    
    assert exc_info.value.status_code == 401
    assert "Could not validate credentials" in str(exc_info.value.detail)


@pytest.mark.unit
async def test_get_current_active_user_inactive():
    """Test getting current active user when user is inactive."""
    user = User(
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        hashed_password="hashed",
        role=UserRole.USER,
        is_active=False,  # Inactive user
    )
    
    with pytest.raises(HTTPException) as exc_info:
        await get_current_active_user(user)
    
    assert exc_info.value.status_code == 400
    assert "Inactive user" in str(exc_info.value.detail)


@pytest.mark.unit
async def test_get_current_verified_user_unverified():
    """Test getting current verified user when user is unverified."""
    user = User(
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        hashed_password="hashed",
        role=UserRole.USER,
        is_active=True,
        is_verified=False,  # Unverified user
    )
    
    with pytest.raises(HTTPException) as exc_info:
        await get_current_verified_user(user)
    
    assert exc_info.value.status_code == 400
    assert "Email not verified" in str(exc_info.value.detail)


@pytest.mark.unit
async def test_get_current_admin_user_not_admin():
    """Test getting current admin user when user is not admin."""
    user = User(
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        hashed_password="hashed",
        role=UserRole.USER,  # Not admin
        is_active=True,
    )
    
    with pytest.raises(HTTPException) as exc_info:
        await get_current_admin_user(user)
    
    assert exc_info.value.status_code == 403
    assert "Not enough permissions" in str(exc_info.value.detail)


@pytest.mark.unit
async def test_get_optional_current_user_no_credentials(test_db_session):
    """Test getting optional current user with no credentials."""
    result = await get_optional_current_user(None, test_db_session)
    assert result is None


@pytest.mark.unit
async def test_get_optional_current_user_invalid_token(test_db_session):
    """Test getting optional current user with invalid token."""
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid_token")
    result = await get_optional_current_user(credentials, test_db_session)
    assert result is None
