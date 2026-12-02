"""
============================================
RetryHistory ORM Model (Phase 8)
============================================
Audits retry controller decisions, backoff delays, duplicate blocks,
and stop conditions.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.reasoning_session import ReasoningSession


class RetryHistory(Base, TimestampMixin):
    """
    RetryHistory logs retry governance decisions across reasoning attempts.
    """

    __tablename__ = "retry_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reasoning_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    decision: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    backoff_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)

    # Relationships
    session: Mapped["ReasoningSession"] = relationship("ReasoningSession", back_populates="retries")
