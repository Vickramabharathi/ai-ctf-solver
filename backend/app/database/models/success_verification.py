"""
============================================
SuccessVerification ORM Model (Phase 8)
============================================
Stores independent verification checks preventing unverified
AI-generated claims of success.
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.reasoning_session import ReasoningSession


class SuccessVerification(Base, TimestampMixin):
    """
    SuccessVerification records independent verification evidence.
    """

    __tablename__ = "success_verifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reasoning_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attempt_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("reasoning_attempts.id", ondelete="SET NULL"),
        nullable=True,
    )
    verification_method: Mapped[str] = mapped_column(String(50), nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    candidate_flag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    evidence_reference: Mapped[str] = mapped_column(Text, default="", nullable=False)
    verification_details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    # Relationships
    session: Mapped["ReasoningSession"] = relationship("ReasoningSession", back_populates="verifications")
