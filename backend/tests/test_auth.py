"""
============================================
Authentication API & Service Tests
============================================
Verifies:
- Registration with valid data
- Password complexity validation
- Duplicate username and email prevention
- Login with valid and invalid credentials
- Refresh token rotation
- Logout workflow
============================================
"""

from fastapi.testclient import TestClient


class TestAuthentication:
    """Test suite for /api/v1/auth endpoints."""

    def test_register_success(self, client: TestClient):
        """Registering with valid data should succeed and return student role."""
        payload = {
            "email": "new_analyst@ctfsolver.com",
            "username": "new_analyst",
            "password": "StrongPassword123!",
            "full_name": "New Analyst",
        }
        response = client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["email"] == "new_analyst@ctfsolver.com"
        assert data["data"]["username"] == "new_analyst"
        assert "student" in data["data"]["roles"]

    def test_register_weak_password_fails(self, client: TestClient):
        """Weak password must trigger validation failure."""
        payload = {
            "email": "weak@ctfsolver.com",
            "username": "weak_user",
            "password": "123",  # Too short, lacks uppercase & special
        }
        response = client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 422

    def test_register_duplicate_email_fails(self, client: TestClient):
        """Duplicate email should be rejected with 409 Conflict."""
        payload = {
            "email": "dupe@ctfsolver.com",
            "username": "unique_one",
            "password": "Password123!",
        }
        res1 = client.post("/api/v1/auth/register", json=payload)
        assert res1.status_code == 201

        payload["username"] = "unique_two"
        res2 = client.post("/api/v1/auth/register", json=payload)
        assert res2.status_code == 409
        assert "email" in res2.json()["message"].lower()

    def test_register_duplicate_username_fails(self, client: TestClient):
        """Duplicate username should be rejected with 409 Conflict."""
        payload = {
            "email": "first@ctfsolver.com",
            "username": "same_user",
            "password": "Password123!",
        }
        res1 = client.post("/api/v1/auth/register", json=payload)
        assert res1.status_code == 201

        payload["email"] = "second@ctfsolver.com"
        res2 = client.post("/api/v1/auth/register", json=payload)
        assert res2.status_code == 409
        assert "username" in res2.json()["message"].lower()

    def test_login_success(self, client: TestClient):
        """Login with valid credentials returns access and refresh tokens."""
        # First register user
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "login_user@ctfsolver.com",
                "username": "login_user",
                "password": "ValidLoginPassword123!",
            },
        )

        # Login with email
        res = client.post(
            "/api/v1/auth/login",
            json={
                "username_or_email": "login_user@ctfsolver.com",
                "password": "ValidLoginPassword123!",
            },
        )
        assert res.status_code == 200
        data = res.json()["data"]
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

        # Login with username
        res2 = client.post(
            "/api/v1/auth/login",
            json={
                "username_or_email": "login_user",
                "password": "ValidLoginPassword123!",
            },
        )
        assert res2.status_code == 200

    def test_login_invalid_password_fails(self, client: TestClient):
        """Invalid password returns 401 Authentication error."""
        res = client.post(
            "/api/v1/auth/login",
            json={
                "username_or_email": "nonexistent@user.com",
                "password": "WrongPassword123!",
            },
        )
        assert res.status_code == 401

    def test_refresh_token_rotation(self, client: TestClient):
        """Valid refresh token issues a new access token."""
        # Register and get tokens
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "refresh_user@ctfsolver.com",
                "username": "refresh_user",
                "password": "RefreshPassword123!",
            },
        )
        assert reg.status_code == 201

        login_res = client.post(
            "/api/v1/auth/login",
            json={
                "username_or_email": "refresh_user",
                "password": "RefreshPassword123!",
            },
        )
        refresh_token = login_res.json()["data"]["refresh_token"]

        # Call /refresh
        refresh_call = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert refresh_call.status_code == 200
        new_tokens = refresh_call.json()["data"]
        assert "access_token" in new_tokens
        assert "refresh_token" in new_tokens

    def test_logout_endpoint(self, client: TestClient, student_headers: dict[str, str]):
        """Authenticated logout returns success message."""
        res = client.post("/api/v1/auth/logout", headers=student_headers)
        assert res.status_code == 200
        assert res.json()["success"] is True
