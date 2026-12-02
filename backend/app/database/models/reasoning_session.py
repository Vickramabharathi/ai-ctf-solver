"""
============================================
ReasoningSession ORM Model (Phase 8)
============================================
Tracks lifecycle, retry bounds, timeouts, and final verification
state of a self-correcting reasoning session.
============================================
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.challenge import Challenge
    from app.database.models.failure_record import FailureRecord
    from app.database.models.reasoning_attempt import ReasoningAttempt
    from app.database.models.reflection_record import ReflectionRecord
    from app.database.models.retry_history import RetryHistory
    from app.database.models.strategy_history import StrategyHistory
    from app.database.models.success_verification import SuccessVerification


class ReasoningSession(Base, TimestampMixin):
    """
    ReasoningSession entity governing an iterative self-correcting solving loop.
    """

    __tablename__ = "reasoning_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("challenges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(30), default="PENDING", index=True, nullable=False
    )  # PENDING, RUNNING, WAITING_APPROVAL, SUCCEEDED, FAILED, STOPPED, RETRY_EXHAUSTED, TIMED_OUT

    current_attempt: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    per_tool_timeout_seconds: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    total_timeout_seconds: Mapped[int] = mapped_column(Integer, default=300, nullable=False)

    primary_domain: Mapped[str] = mapped_column(String(60), default="Misc", nullable=False)
    final_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    verified_flag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    stop_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    checkpoint_thread_id: Mapped[str] = mapped_column(String(100), nullable=False)

    provider: Mapped[str] = mapped_column(String(50), default="mock", nullable=False)
    model: Mapped[str] = mapped_column(String(100), default="mock-model", nullable=False)
    summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    challenge: Mapped["Challenge"] = relationship("Challenge")
    attempts: Mapped[list["ReasoningAttempt"]] = relationship(
        "ReasoningAttempt",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    failures: Mapped[list["FailureRecord"]] = relationship(
        "FailureRecord",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    strategies: Mapped[list["StrategyHistory"]] = relationship(
        "StrategyHistory",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    reflections: Mapped[list["ReflectionRecord"]] = relationship(
        "ReflectionRecord",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    retries: Mapped[list["RetryHistory"]] = relationship(
        "RetryHistory",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    verifications: Mapped[list["SuccessVerification"]] = relationship(
        "SuccessVerification",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
