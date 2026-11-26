"""
============================================
ClassificationHistory Repository
============================================
Data access layer for ClassificationHistory entities.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.classification_history import ClassificationHistory
from app.database.repositories.base import BaseRepository


class ClassificationHistoryRepository(BaseRepository[ClassificationHistory]):
    """Repository handling historical classification trends."""

    def __init__(self, session: AsyncSession):
        super().__init__(ClassificationHistory, session)

    async def get_by_challenge_id(self, challenge_id: int) -> list[ClassificationHistory]:
        """Fetches classification history for a challenge, newest first."""
        stmt = (
            select(ClassificationHistory)
            .where(ClassificationHistory.challenge_id == challenge_id)
            .order_by(ClassificationHistory.created_at.desc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
