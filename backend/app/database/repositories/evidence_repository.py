"""
============================================
Evidence Repository
============================================
Data access layer for Evidence entities.
Supports filtering evidence by job ID, severity, category, and minimum confidence.
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.evidence import Evidence
from app.database.repositories.base import BaseRepository


class EvidenceRepository(BaseRepository[Evidence]):
    """Repository managing structured cybersecurity evidence."""

    def __init__(self, session: AsyncSession):
        super().__init__(Evidence, session)

    async def list_by_job(
        self,
        job_id: int,
        category: str | None = None,
        min_severity: str | None = None,
    ) -> list[Evidence]:
        """Fetches evidence items for a job, ordered by weight descending."""
        stmt = (
            select(Evidence)
            .where(Evidence.job_id == job_id)
            .order_by(desc(Evidence.weight), desc(Evidence.confidence))
        )
        if category:
            stmt = stmt.where(Evidence.category == category.upper())
        if min_severity:
            stmt = stmt.where(Evidence.severity == min_severity.upper())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    get_by_job_id = list_by_job
