"""
============================================
MemoryRecord ORM Model (Phase 9)
============================================
Stores searchable, versioned, importance-scored cybersecurity memories
across all 7 memory types without ever storing private chain-of-thought.
Sensitive metadata fields are encrypted at rest via Fernet.
============================================
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.memory_feedback import MemoryFeedback
    from app.database.models.memory_version import MemoryVersion
    from app.database.models.user import User


class MemoryRecord(Base, TimestampMixin):
    """
    MemoryRecord entity storing structured CTF experiences and verified outcomes.
    """

    __tablename__ = "memory_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    memory_uid: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    # challenge_memory | evidence_memory | strategy_memory | tool_memory |
    # reflection_memory | knowledge_memory | learning_memory
    memory_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    collection_name: Mapped[str] = mapped_column(String(64), index=True, nullable=False)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content_summary: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)

    category: Mapped[str] = mapped_column(String(60), default="Misc", index=True, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), default="medium", nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    tools_used: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    # Searchable metadata & encrypted sensitive envelope
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    encrypted_sensitive_metadata: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Quality, Versioning & Lifecycle
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    importance_score: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    success_rate: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, default=0.8, nullable=False)
    retrieval_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Source tracking & access control
    source_type: Mapped[str] = mapped_column(String(50), default="SYSTEM", nullable=False)
    source_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    owner_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    is_compressed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    owner: Mapped["User | None"] = relationship("User")
    versions: Mapped[list["MemoryVersion"]] = relationship(
        "MemoryVersion",
        back_populates="memory",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    feedback_entries: Mapped[list["MemoryFeedback"]] = relationship(
        "MemoryFeedback",
        back_populates="memory",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
