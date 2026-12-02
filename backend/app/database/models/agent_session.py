"""
============================================
AgentSession ORM Model
============================================
Tracks collaborative multi-agent reasoning sessions orchestrated by LangGraph.
============================================
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.agent_confidence import AgentConfidence
    from app.database.models.agent_history import AgentHistory
    from app.database.models.agent_reasoning import AgentReasoning
    from app.database.models.challenge import Challenge
    from app.database.models.judge_decision import JudgeDecision
    from app.database.models.planner_history import PlannerHistory


class AgentSession(Base, TimestampMixin):
    """
    AgentSession entity representing a multi-agent collaborative reasoning run.
    """

    __tablename__ = "agent_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("challenges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(30), default="PENDING", index=True, nullable=False
    )  # PENDING, RUNNING, COMPLETED, FAILED
    provider: Mapped[str] = mapped_column(String(50), default="mock", nullable=False)
    model: Mapped[str] = mapped_column(String(100), default="mock-model", nullable=False)

    active_agents: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    primary_domain: Mapped[str] = mapped_column(String(60), default="Misc", nullable=False)
    final_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    challenge: Mapped["Challenge"] = relationship("Challenge")
    agent_reasonings: Mapped[list["AgentReasoning"]] = relationship(
        "AgentReasoning",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    confidence_records: Mapped[list["AgentConfidence"]] = relationship(
        "AgentConfidence",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    history_entries: Mapped[list["AgentHistory"]] = relationship(
        "AgentHistory",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    planner_records: Mapped[list["PlannerHistory"]] = relationship(
        "PlannerHistory",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    judge_decisions: Mapped[list["JudgeDecision"]] = relationship(
        "JudgeDecision",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
