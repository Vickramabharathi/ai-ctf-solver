"""
============================================
ExecutionHistory ORM Model
============================================
Audits completed and terminated tool runs for longitudinal security logging,
compliance, and AI self-learning analytics.
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.challenge import Challenge
    from app.database.models.execution_job import ExecutionJob


class ExecutionHistory(Base, TimestampMixin):
    """
    ExecutionHistory entity providing an immutable historical log of executions.
    """

    __tablename__ = "execution_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("execution_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    challenge_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("challenges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tool_name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    exit_code: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    resource_usage: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    initiated_by: Mapped[str] = mapped_column(String(50), default="AI_AGENT", nullable=False)

    # Relationships
    job: Mapped["ExecutionJob"] = relationship("ExecutionJob", back_populates="history")
    challenge: Mapped["Challenge"] = relationship("Challenge")
