"""
============================================
Users API & RBAC Security Tests
============================================
Verifies:
- Profile retrieval (/me)
- Profile update
- Role-Based Access Control (Admin vs Student permissions)
- Admin user listing
============================================
"""

from fastapi.testclient import TestClient


class TestUsersAndRBAC:
    """Test suite for /api/v1/users endpoints and RBAC."""

    def test_get_current_user_profile(self, client: TestClient, student_headers: dict[str, str]):
        """Authenticated user can fetch their own profile."""
        response = client.get("/api/v1/users/me", headers=student_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["username"] == "student_test"
        assert "student" in data["data"]["roles"]

    def test_get_current_user_unauthorized(self, client: TestClient):
        """Unauthenticated request to /me is rejected with 401."""
        response = client.get("/api/v1/users/me")
        assert response.status_code == 401

    def test_update_profile(self, client: TestClient, student_headers: dict[str, str]):
        """User can update their full name."""
        response = client.put(
            "/api/v1/users/me",
            headers=student_headers,
            json={"full_name": "Updated Student Name"},
        )
        assert response.status_code == 200
        assert response.json()["data"]["full_name"] == "Updated Student Name"

    def test_admin_route_accessed_by_admin_succeeds(
        self, client: TestClient, admin_headers: dict[str, str]
    ):
        """Admin can access /admin-only route."""
        response = client.get("/api/v1/users/admin-only", headers=admin_headers)
        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_admin_route_accessed_by_student_forbidden(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Student accessing /admin-only is rejected with 403 Forbidden."""
        response = client.get("/api/v1/users/admin-only", headers=student_headers)
        assert response.status_code == 403

    def test_student_route_accessed_by_student_succeeds(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Student can access /student-only route."""
        response = client.get("/api/v1/users/student-only", headers=student_headers)
        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_admin_list_users_succeeds(
        self, client: TestClient, admin_headers: dict[str, str]
    ):
        """Admin can list all registered users."""
        response = client.get("/api/v1/users/", headers=admin_headers)
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["total"] >= 1
        assert len(data["items"]) >= 1

    def test_student_list_users_forbidden(
        self, client: TestClient, student_headers: dict[str, str]
    ):
        """Student cannot list all users (403 Forbidden)."""
        response = client.get("/api/v1/users/", headers=student_headers)
        assert response.status_code == 403
