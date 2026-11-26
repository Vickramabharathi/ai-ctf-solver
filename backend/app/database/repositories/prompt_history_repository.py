"""
============================================
PromptHistory Repository
============================================
Data access layer for PromptHistory entities.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.prompt_history import PromptHistory
from app.database.repositories.base import BaseRepository


class PromptHistoryRepository(BaseRepository[PromptHistory]):
    """Repository handling prompt logs and LLM interactions."""

    def __init__(self, session: AsyncSession):
        super().__init__(PromptHistory, session)

    async def get_by_job_id(self, job_id: int) -> list[PromptHistory]:
        """Fetches all prompt executions for a job."""
        stmt = (
            select(PromptHistory)
            .where(PromptHistory.job_id == job_id)
            .order_by(PromptHistory.created_at.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
