"""
============================================
Health Check & Middlewares Tests
============================================
Verifies:
- Root health probe
- API v1 detailed health check with database latency
- Request ID correlation middleware (X-Request-ID)
- Rate limiting middleware headers (X-RateLimit-Limit)
============================================
"""

from fastapi.testclient import TestClient


class TestHealthAndMiddleware:
    """Test suite for health endpoints and global middlewares."""

    def test_root_health_check(self, client: TestClient):
        """Root /health returns health status and database connectivity."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("healthy", "degraded")
        assert "database_connected" in data

    def test_api_v1_health_check(self, client: TestClient):
        """/api/v1/health returns detailed component health breakdown."""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert "components" in data
        assert "database" in data["components"]
        assert data["components"]["database"]["name"] == "PostgreSQL Database"

    def test_request_id_middleware(self, client: TestClient):
        """Every response must contain X-Request-ID header."""
        response = client.get("/")
        assert "X-Request-ID" in response.headers
        assert len(response.headers["X-Request-ID"]) > 10

    def test_request_id_custom_propagation(self, client: TestClient):
        """Client-provided X-Request-ID is preserved in response headers."""
        custom_id = "test-correlation-id-999"
        response = client.get("/", headers={"X-Request-ID": custom_id})
        assert response.headers["X-Request-ID"] == custom_id

    def test_rate_limit_headers_present(self, client: TestClient):
        """Responses include rate limit information headers."""
        response = client.get("/api/v1/users/me")
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
