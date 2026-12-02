"""
============================================
AgentReasoning Repository
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.agent_reasoning import AgentReasoning
from app.database.repositories.base import BaseRepository


class AgentReasoningRepository(BaseRepository[AgentReasoning]):
    """Data access layer for AgentReasoning entities."""

    def __init__(self, session: AsyncSession):
        super().__init__(AgentReasoning, session)

    async def get_by_session_id(self, session_id: int) -> list[AgentReasoning]:
        """Fetches all specialist agent reasoning entries for a session."""
        stmt = (
            select(AgentReasoning)
            .where(AgentReasoning.session_id == session_id)
            .order_by(AgentReasoning.confidence.desc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
