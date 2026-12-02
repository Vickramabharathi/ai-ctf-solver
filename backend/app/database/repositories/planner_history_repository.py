"""
============================================
PlannerHistory Repository
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.planner_history import PlannerHistory
from app.database.repositories.base import BaseRepository


class PlannerHistoryRepository(BaseRepository[PlannerHistory]):
    """Data access layer for PlannerHistory records."""

    def __init__(self, session: AsyncSession):
        super().__init__(PlannerHistory, session)

    async def get_by_session_id(self, session_id: int) -> PlannerHistory | None:
        """Retrieves the solving plan generated for a session."""
        stmt = select(PlannerHistory).where(PlannerHistory.session_id == session_id).limit(1)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def get_latest_by_challenge_id(self, challenge_id: int) -> PlannerHistory | None:
        """Retrieves the most recent solving plan for a challenge."""
        stmt = (
            select(PlannerHistory)
            .where(PlannerHistory.challenge_id == challenge_id)
            .order_by(desc(PlannerHistory.created_at))
            .limit(1)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()
