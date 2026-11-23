"""
============================================
Security Utilities Module
============================================
Provides:
1. Password hashing and verification using passlib + bcrypt.
2. Strong password complexity validation.
3. JWT access and refresh token generation.
4. JWT token decoding and payload validation.
============================================
"""

from datetime import UTC, datetime, timedelta
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ValidationError

# CryptContext configured with bcrypt scheme
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hashes a plain-text password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain-text password against an existing bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


def validate_password_strength(password: str) -> None:
    """
    Validates password complexity against cybersecurity best practices.
    Requirements:
    - At least 8 characters
    - At least 1 uppercase letter
    - At least 1 lowercase letter
    - At least 1 digit
    - At least 1 special symbol
    """
    if len(password) < 8:
        raise ValidationError("Password must be at least 8 characters long")
    if not any(c.isupper() for c in password):
        raise ValidationError("Password must contain at least one uppercase letter")
    if not any(c.islower() for c in password):
        raise ValidationError("Password must contain at least one lowercase letter")
    if not any(c.isdigit() for c in password):
        raise ValidationError("Password must contain at least one digit")
    special_characters = set("!@#$%^&*()-_=+[]{}|;:,.<>?/~`")
    if not any(c in special_characters for c in password):
        raise ValidationError("Password must contain at least one special character")


def create_access_token(
    subject: str | int,
    roles: list[str] | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Generates a cryptographically signed JWT access token.

    Args:
        subject: The unique user identifier (user ID or username)
        roles: List of assigned role names (e.g. ['student', 'admin'])
        expires_delta: Optional custom expiration timedelta

    Returns:
        Encoded JWT access token string
    """
    now = datetime.now(UTC)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode: dict[str, Any] = {
        "sub": str(subject),
        "roles": roles or [],
        "type": "access",
        "iat": now,
        "exp": expire,
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(
    subject: str | int,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Generates a cryptographically signed JWT refresh token.

    Args:
        subject: The unique user identifier
        expires_delta: Optional custom expiration timedelta

    Returns:
        Encoded JWT refresh token string
    """
    now = datetime.now(UTC)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    to_encode: dict[str, Any] = {
        "sub": str(subject),
        "type": "refresh",
        "iat": now,
        "exp": expire,
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    """
    Decodes and validates a JWT token.

    Args:
        token: The encoded JWT token string

    Returns:
        The decoded token payload dict

    Raises:
        AuthenticationError: If token is expired, forged, or malformed
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except JWTError as exc:
        raise AuthenticationError(
            message="Invalid or expired token",
            details={"error": str(exc)},
        ) from exc
