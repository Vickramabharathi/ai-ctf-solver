"""
============================================
Evidence ORM Model
============================================
Represents structured cybersecurity evidence extracted during static analysis.
Includes category, severity, weight, confidence, and raw payload data.
Serves as high-confidence input for downstream AI reasoning.
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.analysis_job import AnalysisJob
    from app.database.models.challenge_file import ChallengeFile


class Evidence(Base, TimestampMixin):
    """
    Evidence entity capturing technical findings from static analyzers.
    """

    __tablename__ = "evidence"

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
    category: Mapped[str] = mapped_column(
        String(50), index=True, nullable=False
    )  # METADATA, ENTROPY, BINARY, NETWORK, CRYPTO, FORENSIC, WEB, STEGO
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    severity: Mapped[str] = mapped_column(
        String(20), default="INFO", index=True, nullable=False
    )  # INFO, LOW, MEDIUM, HIGH, CRITICAL
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=90.0, nullable=False)

    # Relationships
    job: Mapped["AnalysisJob"] = relationship("AnalysisJob", back_populates="evidence_items")
    file: Mapped["ChallengeFile | None"] = relationship("ChallengeFile")

    def __repr__(self) -> str:
        return f"<Evidence(id={self.id}, category='{self.category}', severity='{self.severity}', title='{self.title}')>"
