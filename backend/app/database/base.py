"""
============================================
Database Base & Declarative Model
============================================
Provides:
1. SQLAlchemy 2.0 Base Declarative class
2. TimestampMixin with automatic UTC timestamps
============================================
"""

from datetime import UTC, datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """SQLAlchemy 2.0 declarative base for all ORM models."""
    pass


class TimestampMixin:
    """
    Mixin adding automatic created_at and updated_at UTC timestamps
    to any SQLAlchemy model.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )
