"""
============================================
JudgeDecision ORM Model
============================================
Records authoritative Judge Agent arbitration across competing specialist agents:
confidence comparisons, evidence checks, conflict resolution, and final selection.
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.agent_session import AgentSession
    from app.database.models.challenge import Challenge


class JudgeDecision(Base, TimestampMixin):
    """
    JudgeDecision stores cross-agent conflict resolution and final consensus.
    """

    __tablename__ = "judge_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agent_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    challenge_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("challenges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    selected_agent: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    selected_domain: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    final_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    comparison_matrix: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    conflict_resolution: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    alternative_agents: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    # Relationships
    session: Mapped["AgentSession"] = relationship("AgentSession", back_populates="judge_decisions")
    challenge: Mapped["Challenge"] = relationship("Challenge")
