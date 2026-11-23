"""
============================================
Authentication Schemas
============================================
Data contracts for login, JWT token issuance, refresh, and logout.
============================================
"""

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """Credentials required for user login."""

    username_or_email: str = Field(..., description="Username or email address")
    password: str = Field(..., description="Plain-text password")


class TokenResponse(BaseModel):
    """Access and refresh tokens returned on successful authentication."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105
    expires_in_minutes: int


class RefreshTokenRequest(BaseModel):
    """Payload for refreshing an expired access token."""

    refresh_token: str = Field(..., description="Valid JWT refresh token")


class LogoutResponse(BaseModel):
    """Acknowledgment response after revoking session."""

    message: str = "Logged out successfully"
