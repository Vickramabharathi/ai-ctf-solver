"""
============================================
ReasoningSession Repository (Phase 8)
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.reasoning_session import ReasoningSession
from app.database.repositories.base import BaseRepository


class ReasoningSessionRepository(BaseRepository[ReasoningSession]):
    """Data access layer for self-correcting ReasoningSession entities."""

    def __init__(self, session: AsyncSession):
        super().__init__(ReasoningSession, session)

    async def get_by_challenge_id(self, challenge_id: int) -> list[ReasoningSession]:
        stmt = (
            select(ReasoningSession)
            .where(ReasoningSession.challenge_id == challenge_id)
            .order_by(desc(ReasoningSession.created_at))
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
