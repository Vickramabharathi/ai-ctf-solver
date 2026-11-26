"""
============================================
AIDecision Repository
============================================
Data access layer for AIDecision entities.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.ai_decision import AIDecision
from app.database.repositories.base import BaseRepository


class AIDecisionRepository(BaseRepository[AIDecision]):
    """Repository handling AI decisions, verdicts, and recommendations."""

    def __init__(self, session: AsyncSession):
        super().__init__(AIDecision, session)

    async def get_by_job_id(self, job_id: int) -> list[AIDecision]:
        """Fetches all decisions belonging to a job."""
        stmt = (
            select(AIDecision)
            .where(AIDecision.job_id == job_id)
            .order_by(AIDecision.created_at.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def get_latest_by_challenge_id(self, challenge_id: int) -> AIDecision | None:
        """Fetches the most recent decision recorded for a challenge."""
        stmt = (
            select(AIDecision)
            .where(AIDecision.challenge_id == challenge_id)
            .order_by(AIDecision.created_at.desc())
            .limit(1)
        )
        res = await self.session.execute(stmt)
        return res.scalars().first()
