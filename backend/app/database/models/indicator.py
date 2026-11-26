"""
============================================
Indicator (IOC) ORM Model
============================================
Stores structured Indicators of Compromise (IOCs) and security signals
extracted from files during static analysis: Flags, IPs, URLs, Domains,
Emails, Hashes, Wallets, Mutexes, Registry Keys, Passwords, API Keys.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.analysis_job import AnalysisJob
    from app.database.models.challenge_file import ChallengeFile


class Indicator(Base, TimestampMixin):
    """
    Indicator entity tracking an IOC or CTF flag discovered in a challenge.
    """

    __tablename__ = "indicators"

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
    indicator_type: Mapped[str] = mapped_column(
        String(50), index=True, nullable=False
    )  # FLAG, IP, URL, DOMAIN, EMAIL, HASH, CRYPTO_WALLET, REGISTRY_KEY, MUTEX, API_KEY, SSH_KEY, PASSWORD
    value: Mapped[str] = mapped_column(Text, nullable=False)
    context: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=90.0, nullable=False)

    # Relationships
    job: Mapped["AnalysisJob"] = relationship("AnalysisJob", back_populates="indicators")
    file: Mapped["ChallengeFile | None"] = relationship("ChallengeFile")

    def __repr__(self) -> str:
        return f"<Indicator(id={self.id}, type='{self.indicator_type}', value='{self.value[:30]}')>"
