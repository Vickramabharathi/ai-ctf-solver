"""
============================================
ExecutionMetric ORM Model
============================================
Records CPU, memory, disk, and network metrics sampled from running containers.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.execution_job import ExecutionJob


class ExecutionMetric(Base, TimestampMixin):
    """
    ExecutionMetric records resource consumption during container runtime.
    """

    __tablename__ = "execution_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("execution_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    cpu_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    memory_mb: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    memory_limit_mb: Mapped[float] = mapped_column(Float, default=512.0, nullable=False)
    disk_read_mb: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    disk_write_mb: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    network_rx_kb: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    network_tx_kb: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    job: Mapped["ExecutionJob"] = relationship("ExecutionJob", back_populates="metrics")
