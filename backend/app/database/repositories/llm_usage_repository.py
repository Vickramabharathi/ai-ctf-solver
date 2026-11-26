"""
============================================
LLMUsage Repository
============================================
Data access layer for LLMUsage entities.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.llm_usage import LLMUsage
from app.database.repositories.base import BaseRepository


class LLMUsageRepository(BaseRepository[LLMUsage]):
    """Repository handling token, cost, and latency metrics."""

    def __init__(self, session: AsyncSession):
        super().__init__(LLMUsage, session)

    async def get_by_job_id(self, job_id: int) -> list[LLMUsage]:
        """Fetches all usage records for a specific AI job."""
        stmt = (
            select(LLMUsage)
            .where(LLMUsage.job_id == job_id)
            .order_by(LLMUsage.created_at.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
