"""
============================================
FailureRecord Repository (Phase 8)
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.failure_record import FailureRecord
from app.database.repositories.base import BaseRepository


class FailureRecordRepository(BaseRepository[FailureRecord]):
    """Data access layer for FailureRecord entries."""

    def __init__(self, session: AsyncSession):
        super().__init__(FailureRecord, session)

    async def get_by_session_id(self, session_id: int) -> list[FailureRecord]:
        stmt = (
            select(FailureRecord)
            .where(FailureRecord.session_id == session_id)
            .order_by(FailureRecord.created_at.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
