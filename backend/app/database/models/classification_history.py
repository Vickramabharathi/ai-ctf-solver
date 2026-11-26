"""
============================================
ClassificationHistory ORM Model
============================================
Records historical challenge classifications over time to support self-learning
memory, drift detection, and longitudinal analytics.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.ai_job import AIJob
    from app.database.models.challenge import Challenge


class ClassificationHistory(Base, TimestampMixin):
    """
    ClassificationHistory tracks classification decisions across runs for longitudinal analytics.
    """

    __tablename__ = "classification_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("challenges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ai_job_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ai_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    justification: Mapped[str] = mapped_column(Text, nullable=False)

    # Relationships
    challenge: Mapped["Challenge"] = relationship("Challenge")
    job: Mapped["AIJob"] = relationship("AIJob", back_populates="classification_history")
