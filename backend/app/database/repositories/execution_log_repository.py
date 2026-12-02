"""
============================================
ExecutionLog Repository
============================================
Data access layer for ExecutionLog entities.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.execution_log import ExecutionLog
from app.database.repositories.base import BaseRepository


class ExecutionLogRepository(BaseRepository[ExecutionLog]):
    """Repository managing container stdout/stderr log streams."""

    def __init__(self, session: AsyncSession):
        super().__init__(ExecutionLog, session)

    async def get_by_job_id(self, job_id: int) -> list[ExecutionLog]:
        """Fetches all logs for a job in chronological sequence."""
        stmt = select(ExecutionLog).where(ExecutionLog.job_id == job_id).order_by(ExecutionLog.timestamp.asc())
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
