"""
============================================
AgentReasoning ORM Model
============================================
Persists structured JSON reasoning outputs produced by each specialist agent
during a multi-agent collaborative session.
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.agent_session import AgentSession


class AgentReasoning(Base, TimestampMixin):
    """
    AgentReasoning entity storing individual expert agent analytical outputs.
    """

    __tablename__ = "agent_reasoning"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agent_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    agent_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)

    supporting_evidence: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    recommended_tools: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    next_action: Mapped[str] = mapped_column(Text, default="", nullable=False)
    warnings: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    estimated_success: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    raw_output: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    # Relationships
    session: Mapped["AgentSession"] = relationship("AgentSession", back_populates="agent_reasonings")
