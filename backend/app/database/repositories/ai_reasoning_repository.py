"""
============================================
AIReasoning Repository
============================================
Data access layer for AIReasoning entities.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.ai_reasoning import AIReasoning
from app.database.repositories.base import BaseRepository


class AIReasoningRepository(BaseRepository[AIReasoning]):
    """Repository handling XAI reasoning trail steps."""

    def __init__(self, session: AsyncSession):
        super().__init__(AIReasoning, session)

    async def get_by_job_id(self, job_id: int) -> list[AIReasoning]:
        """Fetches all reasoning steps for a job in chronological order."""
        stmt = (
            select(AIReasoning)
            .where(AIReasoning.job_id == job_id)
            .order_by(AIReasoning.created_at.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
