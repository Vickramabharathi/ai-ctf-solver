"""
============================================
Common Data Transfer Objects & Schemas
============================================
Standard API response envelopes and pagination models.
============================================
"""

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """Standardized API response wrapper envelope."""

    success: bool = True
    message: str | None = None
    data: T | None = None
    error: str | None = None


class PaginationParams(BaseModel):
    """Query parameter model for paginated endpoints."""

    skip: int = Field(default=0, ge=0, description="Offset for pagination")
    limit: int = Field(default=20, ge=1, le=100, description="Items per page")


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated items response."""

    items: list[T]
    total: int
    skip: int
    limit: int
