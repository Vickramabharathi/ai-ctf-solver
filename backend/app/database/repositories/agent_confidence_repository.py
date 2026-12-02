"""
============================================
AgentConfidence Repository
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.agent_confidence import AgentConfidence
from app.database.repositories.base import BaseRepository


class AgentConfidenceRepository(BaseRepository[AgentConfidence]):
    """Data access layer for AgentConfidence calibration records."""

    def __init__(self, session: AsyncSession):
        super().__init__(AgentConfidence, session)

    async def get_by_session_id(self, session_id: int) -> list[AgentConfidence]:
        """Fetches confidence calibration records ordered by score."""
        stmt = (
            select(AgentConfidence)
            .where(AgentConfidence.session_id == session_id)
            .order_by(AgentConfidence.calibrated_confidence.desc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
