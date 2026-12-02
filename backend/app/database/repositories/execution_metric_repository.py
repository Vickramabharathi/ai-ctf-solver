"""
============================================
ExecutionMetric Repository
============================================
Data access layer for ExecutionMetric entities.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.execution_metric import ExecutionMetric
from app.database.repositories.base import BaseRepository


class ExecutionMetricRepository(BaseRepository[ExecutionMetric]):
    """Repository managing container resource utilization telemetry."""

    def __init__(self, session: AsyncSession):
        super().__init__(ExecutionMetric, session)

    async def get_by_job_id(self, job_id: int) -> ExecutionMetric | None:
        """Retrieves performance metrics for a specific execution job."""
        stmt = select(ExecutionMetric).where(ExecutionMetric.job_id == job_id).limit(1)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()
