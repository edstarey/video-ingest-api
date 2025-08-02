"""Main FastAPI application entry point."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy import text

from app.api.routes import api_router
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    logger = structlog.get_logger()

    # Startup
    logger.info("Starting up video-ingest service")

    # Test database connection and create tables (skip in testing)
    settings = get_settings()
    if settings.environment != "testing":
        try:
            async with engine.begin() as conn:
                await conn.execute(text("SELECT 1"))

                # Create tables if they don't exist
                from app.models.base import Base
                await conn.run_sync(Base.metadata.create_all)

            logger.info("Database connection established and tables created")
        except Exception as e:
            logger.error("Failed to connect to database", error=str(e))
            raise

    yield

    # Shutdown
    logger.info("Shutting down video-ingest service")
    if settings.environment != "testing":
        await engine.dispose()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    setup_logging(settings.log_level)

    app = FastAPI(
        title="Video Ingest API",
        description="A microservices-based video management system",
        version="0.1.0",
        docs_url="/docs" if settings.environment != "production" else None,
        redoc_url="/redoc" if settings.environment != "production" else None,
        lifespan=lifespan,
    )

    # Security middleware (skip in testing)
    if settings.allowed_hosts and settings.environment != "testing":
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.allowed_hosts,
        )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API routes
    app.include_router(api_router, prefix="/api/v1")

    # Add health check and root endpoints
    @app.get("/health")
    async def health_check() -> dict[str, str]:
        """Health check endpoint."""
        return {"status": "healthy", "service": "video-ingest"}

    @app.get("/")
    async def root() -> dict[str, str]:
        """Root endpoint."""
        return {"message": "Video Ingest API", "version": "0.1.0"}

    return app


# Create the app instance
app = create_app()
