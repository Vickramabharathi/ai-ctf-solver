"""
============================================
JudgeDecision Repository
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.judge_decision import JudgeDecision
from app.database.repositories.base import BaseRepository


class JudgeDecisionRepository(BaseRepository[JudgeDecision]):
    """Data access layer for JudgeDecision arbitration records."""

    def __init__(self, session: AsyncSession):
        super().__init__(JudgeDecision, session)

    async def get_by_session_id(self, session_id: int) -> JudgeDecision | None:
        """Retrieves the Judge decision for a session."""
        stmt = select(JudgeDecision).where(JudgeDecision.session_id == session_id).limit(1)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def get_latest_by_challenge_id(self, challenge_id: int) -> JudgeDecision | None:
        """Retrieves the most recent Judge decision for a challenge."""
        stmt = (
            select(JudgeDecision)
            .where(JudgeDecision.challenge_id == challenge_id)
            .order_by(desc(JudgeDecision.created_at))
            .limit(1)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()
