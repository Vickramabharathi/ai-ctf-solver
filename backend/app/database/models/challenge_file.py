"""
============================================
ChallengeFile ORM Model
============================================
Represents an uploaded file associated with a challenge.
Stores cryptographic hashes, MIME type, file size,
archive detection flags, and extraction status.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.challenge import Challenge
    from app.database.models.user import User


class ChallengeFile(Base, TimestampMixin):
    """
    ChallengeFile entity tracking an uploaded asset.
    """

    __tablename__ = "challenge_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("challenges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), default="application/octet-stream", nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    md5: Mapped[str] = mapped_column(String(32), index=True, nullable=False)

    is_archive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_extracted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    extracted_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    uploaded_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    # Relationships
    challenge: Mapped["Challenge"] = relationship("Challenge", back_populates="files")
    uploaded_by: Mapped["User | None"] = relationship("User")

    def __repr__(self) -> str:
        return f"<ChallengeFile(id={self.id}, filename='{self.filename}', size={self.file_size})>"
