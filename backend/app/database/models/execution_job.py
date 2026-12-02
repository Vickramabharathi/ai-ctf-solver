"""
============================================
ExecutionJob ORM Model
============================================
Tracks lifecycle, parameters, isolation constraints, and execution telemetry
of security tools run within the autonomous Docker sandbox.
============================================
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.challenge import Challenge
    from app.database.models.execution_history import ExecutionHistory
    from app.database.models.execution_log import ExecutionLog
    from app.database.models.execution_metric import ExecutionMetric
    from app.database.models.tool_result import ToolResult
    from app.database.models.workspace import Workspace


class ExecutionJob(Base, TimestampMixin):
    """
    ExecutionJob entity representing an isolated sandbox tool invocation.
    """

    __tablename__ = "execution_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("challenges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    workspace_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("workspaces.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    tool_name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), default="PENDING", index=True, nullable=False
    )  # PENDING, RUNNING, COMPLETED, FAILED, TIMED_OUT, CANCELLED

    requested_args: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    target_files: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    sanitized_command: Mapped[str] = mapped_column(Text, nullable=False)
    container_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=60, nullable=False)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    challenge: Mapped["Challenge"] = relationship("Challenge")
    workspace: Mapped["Workspace | None"] = relationship("Workspace")
    results: Mapped[list["ToolResult"]] = relationship(
        "ToolResult",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    history: Mapped[list["ExecutionHistory"]] = relationship(
        "ExecutionHistory",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    logs: Mapped[list["ExecutionLog"]] = relationship(
        "ExecutionLog",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    metrics: Mapped[list["ExecutionMetric"]] = relationship(
        "ExecutionMetric",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
