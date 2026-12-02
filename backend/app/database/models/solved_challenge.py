"""
============================================
SolvedChallenge ORM Model (Phase 10)
============================================
Tracks autonomous solving sessions, verified flags, RAG memory usage,
timeline events, and completion outcomes.
============================================
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.challenge import Challenge
    from app.database.models.solver_entities import (
        CompletionMetric,
        SolutionHistory,
        VerificationHistory,
        Writeup,
    )


class SolvedChallenge(Base, TimestampMixin):
    """
    SolvedChallenge entity representing an autonomous end-to-end solving session.
    """

    __tablename__ = "solved_challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("challenges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(30), default="RUNNING", index=True, nullable=False
    )  # RUNNING, SOLVED, FAILED, STOPPED, RETRY_EXHAUSTED
    category: Mapped[str] = mapped_column(String(60), default="Misc", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), default="medium", nullable=False)

    verified_flag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tool_execution_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    rag_memories_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    memory_updated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    stop_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    timeline_events: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    challenge: Mapped["Challenge"] = relationship("Challenge")
    solution_steps: Mapped[list["SolutionHistory"]] = relationship(
        "SolutionHistory",
        back_populates="solved_challenge",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    verifications: Mapped[list["VerificationHistory"]] = relationship(
        "VerificationHistory",
        back_populates="solved_challenge",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    writeups: Mapped[list["Writeup"]] = relationship(
        "Writeup",
        back_populates="solved_challenge",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    metrics: Mapped[list["CompletionMetric"]] = relationship(
        "CompletionMetric",
        back_populates="solved_challenge",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
