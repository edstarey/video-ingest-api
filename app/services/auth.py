"""Authentication service for JWT token management."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Optional

import jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.user import User, UserRole
from app.schemas.auth import TokenData

settings = get_settings()

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """Authentication service for user management and JWT tokens."""

    def __init__(self):
        self.secret_key = settings.secret_key
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 30
        self.refresh_token_expire_days = 7

    def hash_password(self, password: str) -> str:
        """Hash a password using bcrypt."""
        return pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return pwd_context.verify(plain_password, hashed_password)

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Create a JWT access token."""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        
        to_encode.update({"exp": expire, "type": "access"})
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt

    def create_refresh_token(self, data: dict) -> str:
        """Create a JWT refresh token."""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire_days)
        to_encode.update({"exp": expire, "type": "refresh"})
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt

    def verify_token(self, token: str, token_type: str = "access") -> Optional[TokenData]:
        """Verify and decode a JWT token."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            # Check token type
            if payload.get("type") != token_type:
                return None
            
            # Extract user data
            user_id = payload.get("user_id")
            username = payload.get("username")
            email = payload.get("email")
            role = payload.get("role")
            is_active = payload.get("is_active")
            
            if user_id is None or username is None:
                return None
            
            return TokenData(
                user_id=uuid.UUID(user_id),
                username=username,
                email=email,
                role=UserRole(role),
                is_active=is_active,
            )
        except jwt.PyJWTError:
            return None

    async def authenticate_user(self, db: AsyncSession, email: str, password: str) -> Optional[User]:
        """Authenticate a user with email and password."""
        # Get user by email
        query = select(User).where(User.email == email)
        result = await db.execute(query)
        user = result.scalar_one_or_none()
        
        if not user:
            return None
        
        if not self.verify_password(password, user.hashed_password):
            return None
        
        return user

    async def get_user_by_id(self, db: AsyncSession, user_id: uuid.UUID) -> Optional[User]:
        """Get a user by ID."""
        query = select(User).where(User.id == user_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def get_user_by_email(self, db: AsyncSession, email: str) -> Optional[User]:
        """Get a user by email."""
        query = select(User).where(User.email == email)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def get_user_by_username(self, db: AsyncSession, username: str) -> Optional[User]:
        """Get a user by username."""
        query = select(User).where(User.username == username)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def create_user(
        self,
        db: AsyncSession,
        email: str,
        username: str,
        password: str,
        full_name: str,
        role: UserRole = UserRole.USER,
        **kwargs,
    ) -> User:
        """Create a new user."""
        hashed_password = self.hash_password(password)
        
        user = User(
            email=email,
            username=username,
            hashed_password=hashed_password,
            full_name=full_name,
            role=role,
            is_active=True,
            is_verified=False,
            **kwargs,
        )
        
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    def create_token_data(self, user: User) -> dict:
        """Create token data from user object."""
        return {
            "user_id": str(user.id),
            "username": user.username,
            "email": user.email,
            "role": user.role.value if hasattr(user.role, 'value') else user.role,
            "is_active": user.is_active,
        }

    async def refresh_access_token(self, refresh_token: str, db: AsyncSession) -> Optional[str]:
        """Create a new access token from a refresh token."""
        token_data = self.verify_token(refresh_token, token_type="refresh")
        if not token_data:
            return None
        
        # Verify user still exists and is active
        user = await self.get_user_by_id(db, token_data.user_id)
        if not user or not user.is_active:
            return None
        
        # Create new access token
        token_data_dict = self.create_token_data(user)
        access_token = self.create_access_token(token_data_dict)
        return access_token

    async def is_email_taken(self, db: AsyncSession, email: str) -> bool:
        """Check if an email is already taken."""
        user = await self.get_user_by_email(db, email)
        return user is not None

    async def is_username_taken(self, db: AsyncSession, username: str) -> bool:
        """Check if a username is already taken."""
        user = await self.get_user_by_username(db, username)
        return user is not None


# Global auth service instance
auth_service = AuthService()
