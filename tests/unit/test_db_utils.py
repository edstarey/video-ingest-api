"""Unit tests for database utilities."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.utils import DatabaseManager, check_database_connection, get_database_info
from app.models import User, UserRole


@pytest.mark.unit
async def test_check_database_connection(test_db_session: AsyncSession):
    """Test database connection check."""
    is_connected = await check_database_connection(test_db_session)
    assert is_connected is True


@pytest.mark.unit
async def test_get_database_info(test_db_session: AsyncSession):
    """Test getting database information."""
    db_info = await get_database_info(test_db_session)

    assert "connected" in db_info
    assert db_info["connected"] is True
    assert "dialect" in db_info


@pytest.mark.unit
async def test_database_manager_create(test_db_session: AsyncSession):
    """Test DatabaseManager create operation."""
    user_manager = DatabaseManager(User)
    
    user = await user_manager.create(
        test_db_session,
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        hashed_password="hashed_password_123",
        role=UserRole.USER,
    )
    
    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.username == "testuser"
    assert user.full_name == "Test User"
    assert user.role == UserRole.USER


@pytest.mark.unit
async def test_database_manager_get_by_id(test_db_session: AsyncSession):
    """Test DatabaseManager get_by_id operation."""
    user_manager = DatabaseManager(User)
    
    # Create a user first
    user = await user_manager.create(
        test_db_session,
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        hashed_password="hashed_password_123",
        role=UserRole.USER,
    )
    
    # Get the user by ID
    retrieved_user = await user_manager.get_by_id(test_db_session, user.id)
    
    assert retrieved_user is not None
    assert retrieved_user.id == user.id
    assert retrieved_user.email == user.email


@pytest.mark.unit
async def test_database_manager_get_by_id_not_found(test_db_session: AsyncSession):
    """Test DatabaseManager get_by_id with non-existent ID."""
    user_manager = DatabaseManager(User)
    
    # Try to get a user with a random UUID
    random_id = uuid.uuid4()
    retrieved_user = await user_manager.get_by_id(test_db_session, random_id)
    
    assert retrieved_user is None


@pytest.mark.unit
async def test_database_manager_get_all(test_db_session: AsyncSession):
    """Test DatabaseManager get_all operation."""
    user_manager = DatabaseManager(User)
    
    # Create multiple users
    users = []
    for i in range(3):
        user = await user_manager.create(
            test_db_session,
            email=f"test{i}@example.com",
            username=f"testuser{i}",
            full_name=f"Test User {i}",
            hashed_password="hashed_password_123",
            role=UserRole.USER,
        )
        users.append(user)
    
    # Get all users
    all_users = await user_manager.get_all(test_db_session)
    
    assert len(all_users) == 3
    assert all(user.id in [u.id for u in users] for user in all_users)


@pytest.mark.unit
async def test_database_manager_get_all_with_pagination(test_db_session: AsyncSession):
    """Test DatabaseManager get_all with pagination."""
    user_manager = DatabaseManager(User)
    
    # Create multiple users
    for i in range(5):
        await user_manager.create(
            test_db_session,
            email=f"test{i}@example.com",
            username=f"testuser{i}",
            full_name=f"Test User {i}",
            hashed_password="hashed_password_123",
            role=UserRole.USER,
        )
    
    # Get users with pagination
    first_page = await user_manager.get_all(test_db_session, skip=0, limit=2)
    second_page = await user_manager.get_all(test_db_session, skip=2, limit=2)
    
    assert len(first_page) == 2
    assert len(second_page) == 2
    assert first_page[0].id != second_page[0].id


@pytest.mark.unit
async def test_database_manager_update(test_db_session: AsyncSession):
    """Test DatabaseManager update operation."""
    user_manager = DatabaseManager(User)
    
    # Create a user
    user = await user_manager.create(
        test_db_session,
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        hashed_password="hashed_password_123",
        role=UserRole.USER,
    )
    
    # Update the user
    updated_user = await user_manager.update(
        test_db_session,
        user.id,
        full_name="Updated Test User",
        bio="Updated bio",
    )
    
    assert updated_user is not None
    assert updated_user.id == user.id
    assert updated_user.full_name == "Updated Test User"
    assert updated_user.bio == "Updated bio"
    assert updated_user.email == "test@example.com"  # Unchanged


@pytest.mark.unit
async def test_database_manager_update_not_found(test_db_session: AsyncSession):
    """Test DatabaseManager update with non-existent ID."""
    user_manager = DatabaseManager(User)
    
    # Try to update a user with a random UUID
    random_id = uuid.uuid4()
    updated_user = await user_manager.update(
        test_db_session,
        random_id,
        full_name="Updated Test User",
    )
    
    assert updated_user is None


@pytest.mark.unit
async def test_database_manager_delete(test_db_session: AsyncSession):
    """Test DatabaseManager delete operation."""
    user_manager = DatabaseManager(User)
    
    # Create a user
    user = await user_manager.create(
        test_db_session,
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        hashed_password="hashed_password_123",
        role=UserRole.USER,
    )
    
    # Delete the user
    deleted = await user_manager.delete(test_db_session, user.id)
    
    assert deleted is True
    
    # Verify the user is deleted
    retrieved_user = await user_manager.get_by_id(test_db_session, user.id)
    assert retrieved_user is None


@pytest.mark.unit
async def test_database_manager_delete_not_found(test_db_session: AsyncSession):
    """Test DatabaseManager delete with non-existent ID."""
    user_manager = DatabaseManager(User)
    
    # Try to delete a user with a random UUID
    random_id = uuid.uuid4()
    deleted = await user_manager.delete(test_db_session, random_id)
    
    assert deleted is False


@pytest.mark.unit
async def test_database_manager_count(test_db_session: AsyncSession):
    """Test DatabaseManager count operation."""
    user_manager = DatabaseManager(User)
    
    # Initially should be 0
    initial_count = await user_manager.count(test_db_session)
    assert initial_count == 0
    
    # Create some users
    for i in range(3):
        await user_manager.create(
            test_db_session,
            email=f"test{i}@example.com",
            username=f"testuser{i}",
            full_name=f"Test User {i}",
            hashed_password="hashed_password_123",
            role=UserRole.USER,
        )
    
    # Count should be 3
    final_count = await user_manager.count(test_db_session)
    assert final_count == 3
