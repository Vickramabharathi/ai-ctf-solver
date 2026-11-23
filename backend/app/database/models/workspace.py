"""
============================================
Workspace ORM Model
============================================
Represents an isolated directory structure dedicated to a specific challenge.
Each workspace contains isolated folders:
- uploads/
- analysis/
- output/
- logs/
- reports/
- artifacts/
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.artifact import Artifact
    from app.database.models.challenge import Challenge


class Workspace(Base, TimestampMixin):
    """
    Workspace entity managing the physical folder lifecycle on disk.
    """

    __tablename__ = "workspaces"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("challenges.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    workspace_dir: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="ready", nullable=False
    )  # ready, active, archived, cleaning
    total_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    challenge: Mapped["Challenge"] = relationship("Challenge", back_populates="workspace")
    artifacts: Mapped[list["Artifact"]] = relationship(
        "Artifact",
        back_populates="workspace",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Workspace(id={self.id}, challenge_id={self.challenge_id}, status='{self.status}')>"
