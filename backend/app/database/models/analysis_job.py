"""
============================================
AnalysisJob ORM Model
============================================
Tracks static analysis jobs executed against a challenge workspace.
Records lifecycle status, completion metrics, file counts, and overall summary.
============================================
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.analysis_result import AnalysisResult
    from app.database.models.challenge import Challenge
    from app.database.models.evidence import Evidence
    from app.database.models.indicator import Indicator
    from app.database.models.tool_execution import ToolExecution


class AnalysisJob(Base, TimestampMixin):
    """
    AnalysisJob entity representing a complete static analysis workflow run.
    """

    __tablename__ = "analysis_jobs"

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
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    total_files_analyzed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_evidence_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_iocs_found: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    challenge: Mapped["Challenge"] = relationship("Challenge")
    results: Mapped[list["AnalysisResult"]] = relationship(
        "AnalysisResult",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    indicators: Mapped[list["Indicator"]] = relationship(
        "Indicator",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    evidence_items: Mapped[list["Evidence"]] = relationship(
        "Evidence",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    tool_executions: Mapped[list["ToolExecution"]] = relationship(
        "ToolExecution",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<AnalysisJob(id={self.id}, challenge_id={self.challenge_id}, status='{self.status}')>"
