"""
============================================
AIJob Repository
============================================
Data access layer for AIJob entities.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.ai_job import AIJob
from app.database.repositories.base import BaseRepository


class AIJobRepository(BaseRepository[AIJob]):
    """Repository handling persistence and queries for AI analysis jobs."""

    def __init__(self, session: AsyncSession):
        super().__init__(AIJob, session)

    async def get_by_challenge_id(self, challenge_id: int) -> list[AIJob]:
        """Fetches all AI jobs associated with a challenge, newest first."""
        stmt = (
            select(AIJob)
            .where(AIJob.challenge_id == challenge_id)
            .order_by(AIJob.created_at.desc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def get_latest_for_challenge(self, challenge_id: int) -> AIJob | None:
        """Fetches the most recent AI job for a challenge."""
        stmt = (
            select(AIJob)
            .where(AIJob.challenge_id == challenge_id)
            .order_by(AIJob.created_at.desc())
            .limit(1)
        )
        res = await self.session.execute(stmt)
        return res.scalars().first()
