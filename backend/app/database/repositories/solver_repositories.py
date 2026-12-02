"""
============================================
Phase 10 Solver Repositories
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.solved_challenge import SolvedChallenge
from app.database.models.solver_entities import (
    CompletionMetric,
    SolutionHistory,
    VerificationHistory,
    Writeup,
)
from app.database.repositories.base import BaseRepository


class SolvedChallengeRepository(BaseRepository[SolvedChallenge]):
    def __init__(self, session: AsyncSession):
        super().__init__(SolvedChallenge, session)

    async def get_by_challenge_id(self, challenge_id: int) -> list[SolvedChallenge]:
        stmt = (
            select(SolvedChallenge)
            .where(SolvedChallenge.challenge_id == challenge_id)
            .order_by(desc(SolvedChallenge.created_at))
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())


class SolutionHistoryRepository(BaseRepository[SolutionHistory]):
    def __init__(self, session: AsyncSession):
        super().__init__(SolutionHistory, session)

    async def get_by_solved_id(self, solved_challenge_id: int) -> list[SolutionHistory]:
        stmt = (
            select(SolutionHistory)
            .where(SolutionHistory.solved_challenge_id == solved_challenge_id)
            .order_by(SolutionHistory.step_number.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())


class VerificationHistoryRepository(BaseRepository[VerificationHistory]):
    def __init__(self, session: AsyncSession):
        super().__init__(VerificationHistory, session)

    async def get_by_solved_id(self, solved_challenge_id: int) -> list[VerificationHistory]:
        stmt = (
            select(VerificationHistory)
            .where(VerificationHistory.solved_challenge_id == solved_challenge_id)
            .order_by(VerificationHistory.created_at.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())


class WriteupRepository(BaseRepository[Writeup]):
    def __init__(self, session: AsyncSession):
        super().__init__(Writeup, session)

    async def get_by_solved_id(self, solved_challenge_id: int) -> Writeup | None:
        stmt = select(Writeup).where(Writeup.solved_challenge_id == solved_challenge_id).limit(1)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()


class CompletionMetricRepository(BaseRepository[CompletionMetric]):
    def __init__(self, session: AsyncSession):
        super().__init__(CompletionMetric, session)

    async def get_by_solved_id(self, solved_challenge_id: int) -> CompletionMetric | None:
        stmt = (
            select(CompletionMetric)
            .where(CompletionMetric.solved_challenge_id == solved_challenge_id)
            .limit(1)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()
