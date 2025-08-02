"""Database utility functions."""

from __future__ import annotations

import uuid
from typing import Any, Generic, TypeVar

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.base import BaseModel

ModelType = TypeVar("ModelType", bound=BaseModel)


class DatabaseManager(Generic[ModelType]):
    """Generic database manager for CRUD operations."""

    def __init__(self, model: type[ModelType]):
        self.model = model

    async def get_by_id(
        self, db: AsyncSession, id: uuid.UUID, load_relationships: list[str] | None = None
    ) -> ModelType | None:
        """Get a record by ID with optional relationship loading."""
        query = select(self.model).where(self.model.id == id)
        
        if load_relationships:
            for relationship in load_relationships:
                query = query.options(selectinload(getattr(self.model, relationship)))
        
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        load_relationships: list[str] | None = None,
    ) -> list[ModelType]:
        """Get all records with pagination and optional relationship loading."""
        query = select(self.model).offset(skip).limit(limit)
        
        if load_relationships:
            for relationship in load_relationships:
                query = query.options(selectinload(getattr(self.model, relationship)))
        
        result = await db.execute(query)
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, **kwargs: Any) -> ModelType:
        """Create a new record."""
        instance = self.model(**kwargs)
        db.add(instance)
        await db.commit()
        await db.refresh(instance)
        return instance

    async def update(
        self, db: AsyncSession, id: uuid.UUID, **kwargs: Any
    ) -> ModelType | None:
        """Update a record by ID."""
        instance = await self.get_by_id(db, id)
        if not instance:
            return None
        
        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        
        await db.commit()
        await db.refresh(instance)
        return instance

    async def delete(self, db: AsyncSession, id: uuid.UUID) -> bool:
        """Delete a record by ID."""
        instance = await self.get_by_id(db, id)
        if not instance:
            return False
        
        await db.delete(instance)
        await db.commit()
        return True

    async def count(self, db: AsyncSession) -> int:
        """Count total records."""
        query = select(self.model)
        result = await db.execute(query)
        return len(list(result.scalars().all()))


async def check_database_connection(db: AsyncSession) -> bool:
    """Check if database connection is working."""
    try:
        await db.execute(select(1))
        return True
    except Exception:
        return False


async def get_database_info(db: AsyncSession) -> dict[str, Any]:
    """Get database information."""
    try:
        # Check connection first
        await db.execute(select(1))

        # Get database dialect
        dialect_name = str(db.bind.dialect.name)

        # Get version based on dialect
        if dialect_name == "sqlite":
            result = await db.execute(text("SELECT sqlite_version()"))
            version = f"SQLite {result.scalar()}"
        elif dialect_name == "postgresql":
            result = await db.execute(text("SELECT version()"))
            version = result.scalar()
        else:
            version = "Unknown"

        return {
            "connected": True,
            "version": version,
            "dialect": dialect_name,
        }
    except Exception as e:
        return {
            "connected": False,
            "error": str(e),
        }
