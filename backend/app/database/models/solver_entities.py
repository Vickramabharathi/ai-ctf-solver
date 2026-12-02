"""
============================================
Solver History, Verification, Writeups & CompletionMetrics ORM Models (Phase 10)
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.solved_challenge import SolvedChallenge


class SolutionHistory(Base, TimestampMixin):
    """Step-by-step execution and reasoning history for a solving session."""

    __tablename__ = "solution_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    solved_challenge_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("solved_challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    challenge_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    phase_name: Mapped[str] = mapped_column(String(80), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(80), nullable=False)
    tool_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    action_summary: Mapped[str] = mapped_column(Text, nullable=False)
    outcome_status: Mapped[str] = mapped_column(String(30), default="COMPLETED", nullable=False)
    reasoning_excerpt: Mapped[str] = mapped_column(Text, default="", nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    solved_challenge: Mapped["SolvedChallenge"] = relationship(
        "SolvedChallenge", back_populates="solution_steps"
    )


class VerificationHistory(Base, TimestampMixin):
    """Independent verification records preventing hallucinated flags."""

    __tablename__ = "verification_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    solved_challenge_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("solved_challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    verification_method: Mapped[str] = mapped_column(String(60), nullable=False)
    candidate_flag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pattern_matched: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    evidence_reference: Mapped[str] = mapped_column(Text, default="", nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    solved_challenge: Mapped["SolvedChallenge"] = relationship(
        "SolvedChallenge", back_populates="verifications"
    )


class Writeup(Base, TimestampMixin):
    """Generated structured write-up with Markdown, HTML, and PDF exports."""

    __tablename__ = "writeups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    solved_challenge_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("solved_challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    challenge_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False)

    evidence_collected: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    reasoning_summary: Mapped[str] = mapped_column(Text, nullable=False)
    tool_executions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    results_summary: Mapped[str] = mapped_column(Text, nullable=False)
    verified_flag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    lessons_learned: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    recommendations: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    markdown_content: Mapped[str] = mapped_column(Text, nullable=False)
    html_content: Mapped[str] = mapped_column(Text, nullable=False)
    pdf_base64: Mapped[str] = mapped_column(Text, nullable=False)

    solved_challenge: Mapped["SolvedChallenge"] = relationship(
        "SolvedChallenge", back_populates="writeups"
    )


class CompletionMetric(Base, TimestampMixin):
    """Performance and quality metrics captured per solving session."""

    __tablename__ = "completion_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    solved_challenge_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("solved_challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    challenge_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    solve_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    solving_time_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    memory_hits_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tool_execution_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    verification_accuracy: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    explanation_completeness: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    solved_challenge: Mapped["SolvedChallenge"] = relationship(
        "SolvedChallenge", back_populates="metrics"
    )
