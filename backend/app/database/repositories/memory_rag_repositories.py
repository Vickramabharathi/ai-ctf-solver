"""
============================================
MemoryVersion, EmbeddingModel, RetrievalHistory & Knowledge Repositories (Phase 9)
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.embedding_model_record import EmbeddingModelRecord
from app.database.models.knowledge_feedback import KnowledgeBaseEntry, MemoryFeedback
from app.database.models.memory_version import MemoryVersion
from app.database.models.retrieval_history import RetrievalHistory
from app.database.repositories.base import BaseRepository


class MemoryVersionRepository(BaseRepository[MemoryVersion]):
    def __init__(self, session: AsyncSession):
        super().__init__(MemoryVersion, session)

    async def get_by_memory_id(self, memory_id: int) -> list[MemoryVersion]:
        stmt = (
            select(MemoryVersion)
            .where(MemoryVersion.memory_id == memory_id)
            .order_by(desc(MemoryVersion.version_number))
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())


class EmbeddingModelRepository(BaseRepository[EmbeddingModelRecord]):
    def __init__(self, session: AsyncSession):
        super().__init__(EmbeddingModelRecord, session)

    async def get_by_model_name(self, model_name: str) -> EmbeddingModelRecord | None:
        stmt = select(EmbeddingModelRecord).where(EmbeddingModelRecord.model_name == model_name)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()


class RetrievalHistoryRepository(BaseRepository[RetrievalHistory]):
    def __init__(self, session: AsyncSession):
        super().__init__(RetrievalHistory, session)

    async def list_recent(self, limit: int = 50) -> list[RetrievalHistory]:
        stmt = select(RetrievalHistory).order_by(desc(RetrievalHistory.created_at)).limit(limit)
        res = await self.session.execute(stmt)
        return list(res.scalars().all())


class KnowledgeBaseRepository(BaseRepository[KnowledgeBaseEntry]):
    def __init__(self, session: AsyncSession):
        super().__init__(KnowledgeBaseEntry, session)

    async def list_by_domain(self, domain: str | None = None, limit: int = 50) -> list[KnowledgeBaseEntry]:
        stmt = select(KnowledgeBaseEntry)
        if domain:
            stmt = stmt.where(KnowledgeBaseEntry.domain == domain)
        stmt = stmt.order_by(desc(KnowledgeBaseEntry.created_at)).limit(limit)
        res = await self.session.execute(stmt)
        return list(res.scalars().all())


class MemoryFeedbackRepository(BaseRepository[MemoryFeedback]):
    def __init__(self, session: AsyncSession):
        super().__init__(MemoryFeedback, session)

    async def get_by_memory_id(self, memory_id: int) -> list[MemoryFeedback]:
        stmt = select(MemoryFeedback).where(MemoryFeedback.memory_id == memory_id)
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
