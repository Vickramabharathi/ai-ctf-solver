"""
============================================
AnalysisJob Repository
============================================
Data access layer for AnalysisJob entities.
Supports querying by challenge, status, and retrieving latest job.
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.analysis_job import AnalysisJob
from app.database.repositories.base import BaseRepository


class AnalysisJobRepository(BaseRepository[AnalysisJob]):
    """Repository managing static analysis jobs."""

    def __init__(self, session: AsyncSession):
        super().__init__(AnalysisJob, session)

    async def get_latest_by_challenge(self, challenge_id: int) -> AnalysisJob | None:
        """Retrieves the most recent analysis job for a challenge."""
        stmt = (
            select(AnalysisJob)
            .where(AnalysisJob.challenge_id == challenge_id)
            .order_by(desc(AnalysisJob.created_at))
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    get_latest_for_challenge = get_latest_by_challenge

    async def list_by_challenge(
        self, challenge_id: int, skip: int = 0, limit: int = 50
    ) -> list[AnalysisJob]:
        """Lists all analysis jobs executed for a challenge."""
        stmt = (
            select(AnalysisJob)
            .where(AnalysisJob.challenge_id == challenge_id)
            .order_by(desc(AnalysisJob.created_at))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
