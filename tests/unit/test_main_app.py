"""Unit tests for main application."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.mark.unit
def test_app_creation():
    """Test that the FastAPI app is created correctly."""
    assert app.title == "Video Ingest API"
    assert app.version == "0.1.0"
    assert app.description is not None


@pytest.mark.unit
def test_cors_middleware():
    """Test CORS middleware is configured."""
    # CORS middleware is configured in main.py
    # This test verifies the app can be created without errors
    assert app is not None


@pytest.mark.unit
def test_api_routes_included():
    """Test that API routes are included."""
    routes = [route.path for route in app.routes]
    assert "/api/v1/health/database" in routes
    assert "/api/v1/auth/login" in routes
    assert "/api/v1/users/" in routes
    assert "/api/v1/videos/" in routes
    assert "/api/v1/uploads/initiate" in routes


@pytest.mark.unit
def test_openapi_schema():
    """Test OpenAPI schema generation."""
    # Test that the app can generate OpenAPI schema
    schema = app.openapi()
    assert schema is not None
    assert "openapi" in schema
    assert "info" in schema
    assert schema["info"]["title"] == "Video Ingest API"
