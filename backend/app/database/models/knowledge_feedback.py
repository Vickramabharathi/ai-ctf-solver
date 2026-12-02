"""
============================================
KnowledgeBaseEntry & MemoryFeedback ORM Models (Phase 9)
============================================
Stores curated cybersecurity knowledge (MITRE ATT&CK, OWASP, CTF techniques)
and user/agent usefulness feedback on retrieved memories.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.memory_record import MemoryRecord


class KnowledgeBaseEntry(Base, TimestampMixin):
    """
    KnowledgeBaseEntry stores structured CTF and cybersecurity domain knowledge.
    """

    __tablename__ = "knowledge_base"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    domain: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    technique_type: Mapped[str] = mapped_column(String(80), nullable=False)
    mitre_attack_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    owasp_category: Mapped[str | None] = mapped_column(String(80), nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    command_references: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    memory_record_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("memory_records.id", ondelete="SET NULL"), nullable=True
    )


class MemoryFeedback(Base, TimestampMixin):
    """
    MemoryFeedback records helpfulness ratings to reinforce high-value memories.
    """

    __tablename__ = "memory_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    memory_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("memory_records.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    helpful: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    rating: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    memory: Mapped["MemoryRecord"] = relationship("MemoryRecord", back_populates="feedback_entries")
