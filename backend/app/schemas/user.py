"""
============================================
User Schemas
============================================
Request/response schemas and input validation for User endpoints.
Includes password complexity validation and username formatting.
============================================
"""

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import validate_password_strength


class UserBase(BaseModel):
    """Base fields shared across user schemas."""

    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    full_name: str | None = Field(None, max_length=100)

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        """Usernames must be alphanumeric with underscores/hyphens only."""
        v = v.strip()
        if not re.match(r"^[a-zA-Z0-9_-]+$", v):
            raise ValueError("Username can only contain alphanumeric characters, underscores, and hyphens")
        return v


class UserCreate(UserBase):
    """Schema for registering a new user."""

    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        validate_password_strength(v)
        return v


class UserUpdate(BaseModel):
    """Schema for updating an existing user's profile."""

    full_name: str | None = Field(None, max_length=100)
    password: str | None = Field(None, min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_optional_password(cls, v: str | None) -> str | None:
        if v is not None:
            validate_password_strength(v)
        return v


class UserResponse(BaseModel):
    """Public representation of a user profile."""

    id: int
    email: str
    username: str
    full_name: str | None
    is_active: bool
    is_verified: bool
    created_at: datetime
    roles: list[str] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
