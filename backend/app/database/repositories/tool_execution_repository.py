"""
============================================
ToolExecution Repository
============================================
Data access layer for ToolExecution entities.
Tracks CLI and internal analysis command executions, logs, and timings.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.tool_execution import ToolExecution
from app.database.repositories.base import BaseRepository


class ToolExecutionRepository(BaseRepository[ToolExecution]):
    """Repository managing tool execution logs."""

    def __init__(self, session: AsyncSession):
        super().__init__(ToolExecution, session)

    async def list_by_job(self, job_id: int) -> list[ToolExecution]:
        """Fetches all tool execution records for a job."""
        stmt = select(ToolExecution).where(ToolExecution.job_id == job_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
