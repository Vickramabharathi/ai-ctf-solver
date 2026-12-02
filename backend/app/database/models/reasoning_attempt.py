"""
============================================
ReasoningAttempt ORM Model (Phase 8)
============================================
Tracks each individual solving attempt within a self-correcting session.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.failure_record import FailureRecord
    from app.database.models.reasoning_session import ReasoningSession
    from app.database.models.reflection_record import ReflectionRecord
    from app.database.models.strategy_history import StrategyHistory


class ReasoningAttempt(Base, TimestampMixin):
    """
    ReasoningAttempt entity logging one strategy execution cycle.
    """

    __tablename__ = "reasoning_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reasoning_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    strategy_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("strategy_history.id", ondelete="SET NULL"),
        nullable=True,
    )
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False)
    tool_args: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    target_file: Mapped[str | None] = mapped_column(String(255), nullable=True)
    execution_job_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    status: Mapped[str] = mapped_column(
        String(30), default="PENDING", nullable=False
    )  # SUCCEEDED, FAILED, WAITING_APPROVAL, TIMED_OUT, SKIPPED
    result_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    session: Mapped["ReasoningSession"] = relationship("ReasoningSession", back_populates="attempts")
    strategy: Mapped["StrategyHistory | None"] = relationship("StrategyHistory")
    failure_records: Mapped[list["FailureRecord"]] = relationship(
        "FailureRecord",
        back_populates="attempt",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    reflection_records: Mapped[list["ReflectionRecord"]] = relationship(
        "ReflectionRecord",
        back_populates="attempt",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
