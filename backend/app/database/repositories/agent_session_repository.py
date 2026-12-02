"""
============================================
AgentSession Repository
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.agent_session import AgentSession
from app.database.repositories.base import BaseRepository


class AgentSessionRepository(BaseRepository[AgentSession]):
    """Data access layer for AgentSession entities."""

    def __init__(self, session: AsyncSession):
        super().__init__(AgentSession, session)

    async def get_by_challenge_id(self, challenge_id: int) -> list[AgentSession]:
        """Fetches all multi-agent reasoning sessions for a challenge, newest first."""
        stmt = (
            select(AgentSession)
            .where(AgentSession.challenge_id == challenge_id)
            .order_by(desc(AgentSession.created_at))
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def get_latest_for_challenge(self, challenge_id: int) -> AgentSession | None:
        """Retrieves the most recent reasoning session for a challenge."""
        stmt = (
            select(AgentSession)
            .where(AgentSession.challenge_id == challenge_id)
            .order_by(desc(AgentSession.created_at))
            .limit(1)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()
