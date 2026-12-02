"""
============================================
ToolResult ORM Model
============================================
Stores raw stdout/stderr, normalized JSON parsed output, and remediation
recommendations from an executed security tool.
============================================
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.execution_job import ExecutionJob


class ToolResult(Base, TimestampMixin):
    """
    ToolResult entity storing output data and structured intelligence.
    """

    __tablename__ = "tool_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("execution_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tool_name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    exit_code: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    stdout: Mapped[str] = mapped_column(Text, default="", nullable=False)
    stderr: Mapped[str] = mapped_column(Text, default="", nullable=False)
    parsed_results: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    recommendations: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    execution_time_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    job: Mapped["ExecutionJob"] = relationship("ExecutionJob", back_populates="results")

    @property
    def status(self) -> str:
        """Derived execution status based on process exit code."""
        return "SUCCESS" if self.exit_code == 0 else "FAILED"
