"""
============================================
ToolExecution ORM Model
============================================
Logs invocations of CLI and static analysis tools (e.g. readelf, binwalk,
objdump, exiftool, strings) along with exit codes, commands, and timings.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.analysis_job import AnalysisJob


class ToolExecution(Base, TimestampMixin):
    """
    ToolExecution entity tracking command-line or internal tool runs.
    """

    __tablename__ = "tool_executions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("analysis_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tool_name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    command: Mapped[str] = mapped_column(Text, nullable=False)
    exit_code: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stdout: Mapped[str | None] = mapped_column(Text, nullable=True)
    stderr: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_time: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # Relationships
    job: Mapped["AnalysisJob"] = relationship("AnalysisJob", back_populates="tool_executions")

    def __repr__(self) -> str:
        return f"<ToolExecution(tool='{self.tool_name}', exit_code={self.exit_code}, time={self.execution_time:.3f}s)>"
