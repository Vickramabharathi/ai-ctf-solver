"""
============================================
AgentHistory ORM Model
============================================
Stores experiential memory per agent: past reasoning summaries, mistakes,
confidence, successful approaches, and recommended tools.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.agent_session import AgentSession
    from app.database.models.challenge import Challenge


class AgentHistory(Base, TimestampMixin):
    """
    AgentHistory persists experiential memory for each specialist agent.
    """

    __tablename__ = "agent_history"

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
    agent_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    reasoning_summary: Mapped[str] = mapped_column(Text, nullable=False)
    mistakes_noted: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    successful_approaches: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    recommended_tools: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    # Relationships
    session: Mapped["AgentSession"] = relationship("AgentSession", back_populates="history_entries")
    challenge: Mapped["Challenge"] = relationship("Challenge")
