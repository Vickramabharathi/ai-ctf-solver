"""
============================================
ReflectionRecord ORM Model (Phase 8)
============================================
Stores concise, evidence-based reflection summaries answering:
what happened, expected vs actual, root cause, wrong assumptions,
missing information, and corrective adjustments.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import JSON, Float, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.reasoning_attempt import ReasoningAttempt
    from app.database.models.reasoning_session import ReasoningSession


class ReflectionRecord(Base, TimestampMixin):
    """
    ReflectionRecord stores structured post-failure self-reflection outputs.
    """

    __tablename__ = "reflection_records"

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
    what_happened: Mapped[str] = mapped_column(Text, nullable=False)
    what_was_expected: Mapped[str] = mapped_column(Text, nullable=False)
    what_went_wrong: Mapped[str] = mapped_column(Text, nullable=False)
    why_it_failed: Mapped[str] = mapped_column(Text, nullable=False)
    incorrect_assumptions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    missing_information: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    recommended_changes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    confidence_delta: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # Relationships
    session: Mapped["ReasoningSession"] = relationship("ReasoningSession", back_populates="reflections")
    attempt: Mapped["ReasoningAttempt"] = relationship("ReasoningAttempt", back_populates="reflection_records")
