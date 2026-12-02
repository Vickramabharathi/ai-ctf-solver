"""
============================================
MemoryRecord Repository (Phase 9)
============================================
"""

from datetime import UTC, datetime

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.memory_record import MemoryRecord
from app.database.repositories.base import BaseRepository


class MemoryRecordRepository(BaseRepository[MemoryRecord]):
    """Data access layer for searchable, versioned MemoryRecord entities."""

    def __init__(self, session: AsyncSession):
        super().__init__(MemoryRecord, session)

    async def get_by_uid(self, memory_uid: str) -> MemoryRecord | None:
        stmt = select(MemoryRecord).where(MemoryRecord.memory_uid == memory_uid)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def get_by_content_hash(self, content_hash: str) -> MemoryRecord | None:
        stmt = (
            select(MemoryRecord)
            .where(
                MemoryRecord.content_hash == content_hash,
                MemoryRecord.is_archived.is_(False),
            )
            .limit(1)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def list_active(
        self,
        memory_type: str | None = None,
        category: str | None = None,
        limit: int = 100,
    ) -> list[MemoryRecord]:
        stmt = select(MemoryRecord).where(MemoryRecord.is_archived.is_(False))
        if memory_type:
            stmt = stmt.where(MemoryRecord.memory_type == memory_type)
        if category:
            stmt = stmt.where(MemoryRecord.category == category)
        stmt = stmt.order_by(desc(MemoryRecord.importance_score), desc(MemoryRecord.created_at)).limit(limit)
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def list_expired(self) -> list[MemoryRecord]:
        now = datetime.now(UTC)
        stmt = select(MemoryRecord).where(
            MemoryRecord.expires_at.is_not(None),
            MemoryRecord.expires_at < now,
            MemoryRecord.is_archived.is_(False),
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
