"""
============================================
AgentConfidence ORM Model
============================================
Stores confidence calibration metrics, evidence grounding weights,
and selection state across competing specialist agents.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.agent_session import AgentSession


class AgentConfidence(Base, TimestampMixin):
    """
    AgentConfidence tracks calibrated confidence scores for cross-agent comparison.
    """

    __tablename__ = "agent_confidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agent_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    agent_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    raw_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    calibrated_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    evidence_weight: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tool_support_weight: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_selected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    session: Mapped["AgentSession"] = relationship("AgentSession", back_populates="confidence_records")
