"""
============================================
StrategyHistory Repository (Phase 8)
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.strategy_history import StrategyHistory
from app.database.repositories.base import BaseRepository


class StrategyHistoryRepository(BaseRepository[StrategyHistory]):
    """Data access layer for StrategyHistory records."""

    def __init__(self, session: AsyncSession):
        super().__init__(StrategyHistory, session)

    async def get_by_session_id(self, session_id: int) -> list[StrategyHistory]:
        stmt = (
            select(StrategyHistory)
            .where(StrategyHistory.session_id == session_id)
            .order_by(StrategyHistory.attempt_number.asc(), StrategyHistory.rank_score.desc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
