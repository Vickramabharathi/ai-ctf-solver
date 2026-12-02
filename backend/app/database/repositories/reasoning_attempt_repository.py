"""
============================================
ReasoningAttempt Repository (Phase 8)
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.reasoning_attempt import ReasoningAttempt
from app.database.repositories.base import BaseRepository


class ReasoningAttemptRepository(BaseRepository[ReasoningAttempt]):
    """Data access layer for ReasoningAttempt records."""

    def __init__(self, session: AsyncSession):
        super().__init__(ReasoningAttempt, session)

    async def get_by_session_id(self, session_id: int) -> list[ReasoningAttempt]:
        stmt = (
            select(ReasoningAttempt)
            .where(ReasoningAttempt.session_id == session_id)
            .order_by(ReasoningAttempt.attempt_number.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
