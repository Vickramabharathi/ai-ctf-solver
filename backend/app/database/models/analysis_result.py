"""
============================================
AnalysisResult ORM Model
============================================
Stores normalized results produced by an individual static analysis plugin.
Follows standardized schema: plugin, status, confidence, execution_time,
findings, recommendations, and errors.
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.analysis_job import AnalysisJob
    from app.database.models.challenge_file import ChallengeFile


class AnalysisResult(Base, TimestampMixin):
    """
    AnalysisResult entity storing individual plugin execution output.
    """

    __tablename__ = "analysis_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("analysis_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    file_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("challenge_files.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    plugin_name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), default="success", nullable=False
    )  # success, skipped, failed
    confidence: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    execution_time: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    findings: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    recommendations: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    job: Mapped["AnalysisJob"] = relationship("AnalysisJob", back_populates="results")
    file: Mapped["ChallengeFile | None"] = relationship("ChallengeFile")

    def __repr__(self) -> str:
        return f"<AnalysisResult(id={self.id}, plugin='{self.plugin_name}', status='{self.status}')>"
