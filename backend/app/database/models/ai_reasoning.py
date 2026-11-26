"""
============================================
AIReasoning ORM Model
============================================
Stores granular, step-by-step reasoning logs from agents at every stage of the
LangGraph pipeline, enabling full Explainable AI (XAI) traceability.
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.ai_job import AIJob


class AIReasoning(Base, TimestampMixin):
    """
    AIReasoning entity storing transparent thoughts, hypotheses, and justifications.
    """

    __tablename__ = "ai_reasoning"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ai_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    step_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    agent_role: Mapped[str] = mapped_column(String(100), nullable=False)  # Classifier, Judge, Planner
    reasoning_text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    supporting_evidence: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    alternatives_considered: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)

    # Relationships
    job: Mapped["AIJob"] = relationship("AIJob", back_populates="reasoning_steps")
