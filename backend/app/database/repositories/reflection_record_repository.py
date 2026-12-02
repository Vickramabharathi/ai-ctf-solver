"""
============================================
ReflectionRecord Repository (Phase 8)
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.reflection_record import ReflectionRecord
from app.database.repositories.base import BaseRepository


class ReflectionRecordRepository(BaseRepository[ReflectionRecord]):
    """Data access layer for ReflectionRecord entries."""

    def __init__(self, session: AsyncSession):
        super().__init__(ReflectionRecord, session)

    async def get_by_session_id(self, session_id: int) -> list[ReflectionRecord]:
        stmt = (
            select(ReflectionRecord)
            .where(ReflectionRecord.session_id == session_id)
            .order_by(ReflectionRecord.created_at.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
