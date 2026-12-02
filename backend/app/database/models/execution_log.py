"""
============================================
ExecutionLog ORM Model
============================================
Chronological stream logs capturing stdout/stderr chunks and lifecycle
events during container execution.
============================================
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.execution_job import ExecutionJob


class ExecutionLog(Base, TimestampMixin):
    """
    ExecutionLog tracks granular log entries produced during container execution.
    """

    __tablename__ = "execution_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("execution_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    log_level: Mapped[str] = mapped_column(String(20), default="INFO", nullable=False)
    source: Mapped[str] = mapped_column(String(50), default="SANDBOX", nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relationships
    job: Mapped["ExecutionJob"] = relationship("ExecutionJob", back_populates="logs")
