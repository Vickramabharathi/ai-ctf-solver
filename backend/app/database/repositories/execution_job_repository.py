"""
============================================
ExecutionJob Repository
============================================
Data access layer for ExecutionJob entities.
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.execution_job import ExecutionJob
from app.database.repositories.base import BaseRepository


class ExecutionJobRepository(BaseRepository[ExecutionJob]):
    """Repository handling execution jobs for sandbox tool invocations."""

    def __init__(self, session: AsyncSession):
        super().__init__(ExecutionJob, session)

    async def get_by_challenge_id(self, challenge_id: int) -> list[ExecutionJob]:
        """Fetches execution jobs for a challenge, newest first."""
        stmt = (
            select(ExecutionJob)
            .where(ExecutionJob.challenge_id == challenge_id)
            .order_by(desc(ExecutionJob.created_at))
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def get_latest_for_challenge(self, challenge_id: int) -> ExecutionJob | None:
        """Retrieves most recent execution job for a challenge."""
        stmt = (
            select(ExecutionJob)
            .where(ExecutionJob.challenge_id == challenge_id)
            .order_by(desc(ExecutionJob.created_at))
            .limit(1)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()
