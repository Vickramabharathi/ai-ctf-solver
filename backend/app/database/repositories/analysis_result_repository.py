"""
============================================
AnalysisResult Repository
============================================
Data access layer for AnalysisResult entities.
Supports querying results by job ID, plugin name, and file ID.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.analysis_result import AnalysisResult
from app.database.repositories.base import BaseRepository


class AnalysisResultRepository(BaseRepository[AnalysisResult]):
    """Repository managing plugin execution results."""

    def __init__(self, session: AsyncSession):
        super().__init__(AnalysisResult, session)

    async def list_by_job(self, job_id: int) -> list[AnalysisResult]:
        """Fetches all plugin results associated with a given analysis job."""
        stmt = select(AnalysisResult).where(AnalysisResult.job_id == job_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_job_and_plugin(
        self, job_id: int, plugin_name: str
    ) -> list[AnalysisResult]:
        """Fetches results for a specific plugin within a job."""
        stmt = (
            select(AnalysisResult)
            .where(AnalysisResult.job_id == job_id)
            .where(AnalysisResult.plugin_name == plugin_name)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
