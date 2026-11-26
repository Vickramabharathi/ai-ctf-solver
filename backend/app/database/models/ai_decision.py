"""
============================================
AIDecision ORM Model
============================================
Records formal decisions made by AI agents (e.g. Challenge Classifier,
SOC Lead Judge, Specialist Selector, Strategy Planner) including XAI reasoning,
confidence metrics, and alternative hypotheses.
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.ai_job import AIJob
    from app.database.models.challenge import Challenge


class AIDecision(Base, TimestampMixin):
    """
    AIDecision entity storing structured verdicts and rationale from AI agents.
    """

    __tablename__ = "ai_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ai_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    challenge_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("challenges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    decision_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # CLASSIFICATION, JUDGE_VERDICT, SPECIALIST_ROUTE, SOLUTION_STRATEGY

    primary_category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reasoning_summary: Mapped[str] = mapped_column(Text, nullable=False)

    evidence_used: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    alternative_categories: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    recommended_specialist: Mapped[str | None] = mapped_column(String(100), nullable=True)
    solution_strategy: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    risks_and_pitfalls: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    raw_decision: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    # Relationships
    job: Mapped["AIJob"] = relationship("AIJob", back_populates="decisions")
    challenge: Mapped["Challenge"] = relationship("Challenge")
