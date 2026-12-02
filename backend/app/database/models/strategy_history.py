"""
============================================
StrategyHistory ORM Model (Phase 8)
============================================
Stores every generated, ranked, rejected (duplicate), or executed strategy
alongside multi-factor ranking criteria.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.reasoning_session import ReasoningSession


class StrategyHistory(Base, TimestampMixin):
    """
    StrategyHistory tracks candidate and executed strategies across attempts.
    """

    __tablename__ = "strategy_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reasoning_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    strategy_signature: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(60), nullable=False)
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False)
    arguments: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    target_file: Mapped[str | None] = mapped_column(String(255), nullable=True)

    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    expected_outcome: Mapped[str] = mapped_column(Text, nullable=False)

    evidence_relevance: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    expected_success_prob: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    execution_cost: Mapped[float] = mapped_column(Float, default=0.2, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(20), default="LOW", nullable=False)
    rank_score: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)

    status: Mapped[str] = mapped_column(
        String(30), default="PROPOSED", nullable=False
    )  # PROPOSED, VALIDATED, EXECUTED, SUCCEEDED, FAILED, REJECTED_DUPLICATE, PENDING_APPROVAL

    # Relationships
    session: Mapped["ReasoningSession"] = relationship("ReasoningSession", back_populates="strategies")
