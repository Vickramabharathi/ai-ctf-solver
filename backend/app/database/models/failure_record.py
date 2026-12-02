"""
============================================
FailureRecord ORM Model (Phase 8)
============================================
Classifies and records tool errors, invalid assumptions, timeouts,
empty outputs, and conflicting evidence across attempts.
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.reasoning_attempt import ReasoningAttempt
    from app.database.models.reasoning_session import ReasoningSession


class FailureRecord(Base, TimestampMixin):
    """
    FailureRecord entity documenting diagnosed failures per attempt.
    """

    __tablename__ = "failure_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reasoning_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attempt_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reasoning_attempts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    failure_category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", nullable=False)
    error_message: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    # Relationships
    session: Mapped["ReasoningSession"] = relationship("ReasoningSession", back_populates="failures")
    attempt: Mapped["ReasoningAttempt"] = relationship("ReasoningAttempt", back_populates="failure_records")
