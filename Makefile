.PHONY: help install install-dev test test-unit test-integration test-cov lint format type-check clean run migrate migrate-upgrade migrate-downgrade docker-build docker-run

# Default target
help:
	@echo "Available targets:"
	@echo "  install          Install production dependencies"
	@echo "  install-dev      Install development dependencies"
	@echo "  test             Run all tests"
	@echo "  test-unit        Run unit tests only"
	@echo "  test-integration Run integration tests only"
	@echo "  test-cov         Run tests with coverage report"
	@echo "  lint             Run linting (ruff)"
	@echo "  format           Format code (black + ruff)"
	@echo "  type-check       Run type checking (mypy)"
	@echo "  clean            Clean up temporary files"
	@echo "  run              Run the development server"
	@echo "  migrate          Create new migration"
	@echo "  migrate-upgrade  Apply migrations"
	@echo "  migrate-downgrade Downgrade migrations"
	@echo "  docker-build     Build Docker image"
	@echo "  docker-run       Run Docker container"

# Python and pip configuration
PYTHON := python3.11
PIP := $(PYTHON) -m pip
VENV := .venv
VENV_PYTHON := $(VENV)/bin/python
VENV_PIP := $(VENV)/bin/pip

# Create virtual environment if it doesn't exist
$(VENV):
	$(PYTHON) -m venv $(VENV)
	$(VENV_PIP) install --upgrade pip setuptools wheel

# Install production dependencies
install: $(VENV)
	$(VENV_PIP) install -r requirements.txt

# Install development dependencies
install-dev: $(VENV)
	$(VENV_PIP) install -r requirements-dev.txt
	$(VENV)/bin/pre-commit install

# Run all tests
test: install-dev
	$(VENV)/bin/pytest

# Run unit tests only
test-unit: install-dev
	$(VENV)/bin/pytest -m "unit or not integration"

# Run integration tests only
test-integration: install-dev
	$(VENV)/bin/pytest -m integration

# Run tests with coverage
test-cov: install-dev
	$(VENV)/bin/pytest --cov=app --cov-report=html --cov-report=term-missing

# Lint code
lint: install-dev
	$(VENV)/bin/ruff check app tests
	$(VENV)/bin/black --check app tests

# Format code
format: install-dev
	$(VENV)/bin/black app tests
	$(VENV)/bin/ruff check --fix app tests

# Type checking
type-check: install-dev
	$(VENV)/bin/mypy app

# Clean up temporary files
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf .mypy_cache/
	rm -rf .ruff_cache/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# Run development server
run: install-dev
	$(VENV)/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Database migrations
migrate: install-dev
	$(VENV)/bin/alembic revision --autogenerate -m "$(MESSAGE)"

migrate-upgrade: install-dev
	$(VENV)/bin/alembic upgrade head

migrate-downgrade: install-dev
	$(VENV)/bin/alembic downgrade -1

# Docker commands
docker-build:
	docker build -t video-ingest:latest .

docker-run:
	docker run -p 8000:8000 --env-file .env video-ingest:latest

# Development workflow shortcuts
dev-setup: install-dev migrate-upgrade
	@echo "Development environment setup complete!"

check: lint type-check test-unit
	@echo "All checks passed!"

ci: install-dev lint type-check test-cov
	@echo "CI pipeline completed!"
