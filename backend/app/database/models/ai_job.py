"""
============================================
AIJob ORM Model
============================================
Tracks execution lifecycle, resource consumption, and aggregated
results of multi-agent AI analysis jobs on challenges.
============================================
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.ai_decision import AIDecision
    from app.database.models.ai_reasoning import AIReasoning
    from app.database.models.challenge import Challenge
    from app.database.models.classification_history import ClassificationHistory
    from app.database.models.llm_usage import LLMUsage
    from app.database.models.prompt_history import PromptHistory


class AIJob(Base, TimestampMixin):
    """
    AIJob entity representing an execution of the AI Multi-Agent reasoning pipeline.
    """

    __tablename__ = "ai_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("challenges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(30), default="PENDING", index=True, nullable=False
    )  # PENDING, RUNNING, COMPLETED, FAILED, CANCELLED
    provider: Mapped[str] = mapped_column(String(50), default="mock", nullable=False)
    model: Mapped[str] = mapped_column(String(100), default="mock-model", nullable=False)

    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    execution_time_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    challenge: Mapped["Challenge"] = relationship("Challenge")
    decisions: Mapped[list["AIDecision"]] = relationship(
        "AIDecision",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    reasoning_steps: Mapped[list["AIReasoning"]] = relationship(
        "AIReasoning",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    prompt_history: Mapped[list["PromptHistory"]] = relationship(
        "PromptHistory",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    usage_records: Mapped[list["LLMUsage"]] = relationship(
        "LLMUsage",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    classification_history: Mapped[list["ClassificationHistory"]] = relationship(
        "ClassificationHistory",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
