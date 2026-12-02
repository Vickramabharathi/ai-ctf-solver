"""
============================================
RetryHistory & SuccessVerification Repositories (Phase 8)
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.retry_history import RetryHistory
from app.database.models.success_verification import SuccessVerification
from app.database.repositories.base import BaseRepository


class RetryHistoryRepository(BaseRepository[RetryHistory]):
    """Data access layer for RetryHistory entries."""

    def __init__(self, session: AsyncSession):
        super().__init__(RetryHistory, session)

    async def get_by_session_id(self, session_id: int) -> list[RetryHistory]:
        stmt = (
            select(RetryHistory)
            .where(RetryHistory.session_id == session_id)
            .order_by(RetryHistory.attempt_number.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())


class SuccessVerificationRepository(BaseRepository[SuccessVerification]):
    """Data access layer for SuccessVerification entries."""

    def __init__(self, session: AsyncSession):
        super().__init__(SuccessVerification, session)

    async def get_by_session_id(self, session_id: int) -> list[SuccessVerification]:
        stmt = (
            select(SuccessVerification)
            .where(SuccessVerification.session_id == session_id)
            .order_by(SuccessVerification.created_at.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
