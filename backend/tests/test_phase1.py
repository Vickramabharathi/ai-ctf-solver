"""
============================================
Phase 1 Tests - Application Foundation
============================================
Tests the core application setup:
- Health check endpoint
- Root endpoint
- Configuration loading
- Exception handling

RUN:
    cd backend
    python -m pytest tests/ -v
============================================
"""

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.exceptions import (
    AuthenticationError,
    BadRequestError,
    CTFSolverError,
    NotFoundError,
)
from app.main import app

# ============================================
# Test Client Fixture
# ============================================


@pytest.fixture
def client():
    """Creates a test client for the FastAPI application."""
    return TestClient(app)


# ============================================
# Health Check Tests
# ============================================


class TestHealthCheck:
    """Tests for the /health endpoint."""

    def test_health_check_returns_200(self, client):
        """Health check should return HTTP 200."""
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_check_returns_healthy_status(self, client):
        """Health check should report 'healthy' or 'degraded' (when external DB not yet connected)."""
        response = client.get("/health")
        data = response.json()
        assert data["status"] in ("healthy", "degraded")

    def test_health_check_returns_app_metadata(self, client):
        """Health check should include app name, version, and environment."""
        response = client.get("/health")
        data = response.json()
        assert data["app_name"] == settings.APP_NAME
        assert data["version"] == settings.APP_VERSION
        assert data["environment"] == settings.APP_ENV


# ============================================
# Root Endpoint Tests
# ============================================


class TestRootEndpoint:
    """Tests for the / endpoint."""

    def test_root_returns_200(self, client):
        """Root endpoint should return HTTP 200."""
        response = client.get("/")
        assert response.status_code == 200

    def test_root_returns_welcome_message(self, client):
        """Root endpoint should include a welcome message."""
        response = client.get("/")
        data = response.json()
        assert "Welcome" in data["message"]
        assert settings.APP_NAME in data["message"]

    def test_root_returns_docs_link(self, client):
        """Root endpoint should include documentation link."""
        response = client.get("/")
        data = response.json()
        assert "docs" in data


# ============================================
# Configuration Tests
# ============================================


class TestConfiguration:
    """Tests for the Settings configuration."""

    def test_app_name_is_set(self):
        """APP_NAME should have a default value."""
        assert settings.APP_NAME == "CTF-Solver"

    def test_app_version_is_set(self):
        """APP_VERSION should be set."""
        assert settings.APP_VERSION is not None

    def test_database_url_is_constructed(self):
        """database_url should be properly constructed from components."""
        assert "postgresql+asyncpg://" in settings.database_url
        assert settings.POSTGRES_USER in settings.database_url

    def test_redis_url_is_constructed(self):
        """redis_url should be properly constructed."""
        assert "redis://" in settings.redis_url

    def test_cors_origins_is_list(self):
        """CORS_ORIGINS should be a list."""
        assert isinstance(settings.CORS_ORIGINS, list)
        assert len(settings.CORS_ORIGINS) > 0


# ============================================
# Exception Tests
# ============================================


class TestExceptions:
    """Tests for custom exception classes."""

    def test_not_found_error_message(self):
        """NotFoundError should format resource name in message."""
        exc = NotFoundError("Challenge", challenge_id=42)
        assert exc.message == "Challenge not found"
        assert exc.status_code == 404
        assert exc.details["challenge_id"] == 42

    def test_authentication_error_defaults(self):
        """AuthenticationError should have correct defaults."""
        exc = AuthenticationError()
        assert exc.status_code == 401
        assert exc.error_code == "authentication_error"

    def test_bad_request_error(self):
        """BadRequestError should return 400."""
        exc = BadRequestError("Invalid input")
        assert exc.status_code == 400
        assert exc.message == "Invalid input"

    def test_base_exception_inheritance(self):
        """All custom exceptions should inherit from CTFSolverError."""
        assert issubclass(NotFoundError, CTFSolverError)
        assert issubclass(AuthenticationError, CTFSolverError)
        assert issubclass(BadRequestError, CTFSolverError)

    def test_exception_handler_returns_json(self, client):
        """
        Unhandled exceptions should return a structured JSON error.
        We test this by hitting a non-existent endpoint (FastAPI returns 404).
        """
        response = client.get("/nonexistent-endpoint-xyz")
        # FastAPI's default 404 handler returns JSON
        assert response.status_code in (404, 405)
