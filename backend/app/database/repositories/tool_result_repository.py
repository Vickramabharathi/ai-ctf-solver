"""
============================================
ToolResult Repository
============================================
Data access layer for ToolResult entities.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.tool_result import ToolResult
from app.database.repositories.base import BaseRepository


class ToolResultRepository(BaseRepository[ToolResult]):
    """Repository managing tool outputs and parsed intelligence."""

    def __init__(self, session: AsyncSession):
        super().__init__(ToolResult, session)

    async def get_by_job_id(self, job_id: int) -> ToolResult | None:
        """Retrieves output for a specific execution job."""
        stmt = select(ToolResult).where(ToolResult.job_id == job_id).limit(1)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()
