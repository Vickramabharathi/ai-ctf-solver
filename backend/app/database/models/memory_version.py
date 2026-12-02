"""
============================================
MemoryVersion ORM Model (Phase 9)
============================================
Maintains full immutable version snapshots whenever a memory record
is updated, compressed, or deduplicated-merged.
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.memory_record import MemoryRecord


class MemoryVersion(Base, TimestampMixin):
    """
    MemoryVersion tracks historical snapshots of a MemoryRecord.
    """

    __tablename__ = "memory_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    memory_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("memory_records.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    content_summary: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    change_reason: Mapped[str] = mapped_column(String(255), default="Initial creation", nullable=False)

    # Relationships
    memory: Mapped["MemoryRecord"] = relationship("MemoryRecord", back_populates="versions")
