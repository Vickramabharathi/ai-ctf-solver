"""
============================================
Challenge ORM Model
============================================
Represents a CTF challenge uploaded or entered into the platform.
Tracks metadata (difficulty, category, author, points, tags)
and maintains relationships to uploaded files, workspace, and artifacts.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.artifact import Artifact
    from app.database.models.challenge_file import ChallengeFile
    from app.database.models.user import User
    from app.database.models.workspace import Workspace


class Challenge(Base, TimestampMixin):
    """
    Challenge entity representing a CTF task.
    """

    __tablename__ = "challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(
        String(20), default="medium", index=True, nullable=False
    )  # easy, medium, hard, insane
    expected_category: Mapped[str] = mapped_column(
        String(50), default="misc", index=True, nullable=False
    )  # web, crypto, forensics, reverse, pwn, osint, misc
    author: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source_platform: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )  # HackTheBox, TryHackMe, PicoCTF, Custom
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    points: Mapped[int] = mapped_column(Integer, default=100, nullable=False)

    created_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Relationships
    created_by: Mapped["User | None"] = relationship("User")
    files: Mapped[list["ChallengeFile"]] = relationship(
        "ChallengeFile",
        back_populates="challenge",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    workspace: Mapped["Workspace | None"] = relationship(
        "Workspace",
        back_populates="challenge",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    artifacts: Mapped[list["Artifact"]] = relationship(
        "Artifact",
        back_populates="challenge",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Challenge(id={self.id}, title='{self.title}', category='{self.expected_category}')>"
