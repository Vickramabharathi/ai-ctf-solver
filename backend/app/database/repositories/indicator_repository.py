"""
============================================
Indicator (IOC) Repository
============================================
Data access layer for Indicator entities.
Supports filtering indicators by job ID, type (FLAG, IP, URL), and keyword search.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.indicator import Indicator
from app.database.repositories.base import BaseRepository


class IndicatorRepository(BaseRepository[Indicator]):
    """Repository managing IOCs and discovered flags."""

    def __init__(self, session: AsyncSession):
        super().__init__(Indicator, session)

    async def list_by_job(
        self, job_id: int, indicator_type: str | None = None
    ) -> list[Indicator]:
        """Fetches indicators for a job, optionally filtered by indicator type."""
        stmt = select(Indicator).where(Indicator.job_id == job_id)
        if indicator_type:
            stmt = stmt.where(Indicator.indicator_type == indicator_type.upper())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_flags_by_job(self, job_id: int) -> list[Indicator]:
        """Convenience method to retrieve discovered CTF flags for a job."""
        return await self.list_by_job(job_id, indicator_type="FLAG")

    get_by_job_id = list_by_job
