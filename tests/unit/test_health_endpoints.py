"""Unit tests for health check endpoints."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.unit
def test_database_health_check(test_client: TestClient):
    """Test database health check endpoint."""
    response = test_client.get("/api/v1/health/database")
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "healthy"
    assert "database" in data
    assert data["database"]["connected"] is True
    assert "dialect" in data["database"]


@pytest.mark.unit
def test_detailed_health_check(test_client: TestClient):
    """Test detailed health check endpoint."""
    response = test_client.get("/api/v1/health/detailed")
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "healthy"
    assert "database" in data
    assert "system" in data
    assert "services" in data
    
    # Check database info
    assert data["database"]["connected"] is True
    
    # Check system info
    system = data["system"]
    assert "platform" in system
    assert "python_version" in system
    assert "cpu_count" in system
    assert "memory_total_gb" in system
    
    # Check services
    services = data["services"]
    assert services["database"] == "healthy"
    assert services["api"] == "healthy"
