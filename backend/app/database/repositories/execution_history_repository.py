"""
============================================
ExecutionHistory Repository
============================================
Data access layer for ExecutionHistory entities.
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.execution_history import ExecutionHistory
from app.database.repositories.base import BaseRepository


class ExecutionHistoryRepository(BaseRepository[ExecutionHistory]):
    """Repository handling audit and execution logs."""

    def __init__(self, session: AsyncSession):
        super().__init__(ExecutionHistory, session)

    async def get_by_challenge_id(self, challenge_id: int) -> list[ExecutionHistory]:
        """Fetches execution history for a challenge, newest first."""
        stmt = (
            select(ExecutionHistory)
            .where(ExecutionHistory.challenge_id == challenge_id)
            .order_by(desc(ExecutionHistory.created_at))
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
