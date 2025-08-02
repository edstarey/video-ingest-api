"""Unit tests for configuration."""

import pytest

from app.core.config import Settings, get_settings


@pytest.mark.unit
def test_settings_creation():
    """Test settings can be created with defaults."""
    settings = Settings()
    assert settings.environment == "development"
    assert settings.debug is False
    assert settings.log_level == "INFO"
    assert settings.database_pool_size == 10
    assert settings.max_file_size_mb == 500


@pytest.mark.unit
def test_settings_with_custom_values():
    """Test settings can be created with custom values."""
    settings = Settings(
        environment="testing",
        debug=True,
        log_level="DEBUG",
        max_file_size_mb=100,
    )
    assert settings.environment == "testing"
    assert settings.debug is True
    assert settings.log_level == "DEBUG"
    assert settings.max_file_size_mb == 100


@pytest.mark.unit
def test_max_file_size_bytes_property():
    """Test max_file_size_bytes property calculation."""
    settings = Settings(max_file_size_mb=100)
    assert settings.max_file_size_bytes == 100 * 1024 * 1024


@pytest.mark.unit
def test_get_settings_cached():
    """Test get_settings returns cached instance."""
    settings1 = get_settings()
    settings2 = get_settings()
    assert settings1 is settings2


@pytest.mark.unit
def test_cors_origins_parsing():
    """Test CORS origins parsing from string."""
    settings = Settings(cors_origins="http://localhost:3000,http://localhost:3001")
    assert settings.cors_origins == ["http://localhost:3000", "http://localhost:3001"]


@pytest.mark.unit
def test_allowed_hosts_parsing():
    """Test allowed hosts parsing from string."""
    settings = Settings(allowed_hosts="localhost,127.0.0.1,example.com")
    assert settings.allowed_hosts == ["localhost", "127.0.0.1", "example.com"]
