"""
============================================
AgentHistory Repository
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.agent_history import AgentHistory
from app.database.repositories.base import BaseRepository


class AgentHistoryRepository(BaseRepository[AgentHistory]):
    """Data access layer for AgentHistory experiential memory."""

    def __init__(self, session: AsyncSession):
        super().__init__(AgentHistory, session)

    async def get_by_agent_name(self, agent_name: str, limit: int = 20) -> list[AgentHistory]:
        """Retrieves historical experiential memory records for an agent."""
        stmt = (
            select(AgentHistory)
            .where(AgentHistory.agent_name == agent_name)
            .order_by(desc(AgentHistory.created_at))
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
