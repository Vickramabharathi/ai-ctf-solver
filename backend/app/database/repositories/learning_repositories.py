"""
============================================
Phase 11 Coaching & Learning Repositories
============================================
"""

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.learning_entities import (
    CoachingSession,
    LearningHistory,
    LearningProfile,
    ProgressReport,
    Recommendation,
    SkillAssessment,
)
from app.database.repositories.base import BaseRepository


class LearningProfileRepository(BaseRepository[LearningProfile]):
    def __init__(self, session: AsyncSession):
        super().__init__(LearningProfile, session)

    async def get_by_user_id(self, user_id: int) -> LearningProfile | None:
        stmt = select(LearningProfile).where(LearningProfile.user_id == user_id).limit(1)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()


class SkillAssessmentRepository(BaseRepository[SkillAssessment]):
    def __init__(self, session: AsyncSession):
        super().__init__(SkillAssessment, session)

    async def get_by_user_id(self, user_id: int) -> list[SkillAssessment]:
        stmt = (
            select(SkillAssessment)
            .where(SkillAssessment.user_id == user_id)
            .order_by(SkillAssessment.category.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())


class LearningHistoryRepository(BaseRepository[LearningHistory]):
    def __init__(self, session: AsyncSession):
        super().__init__(LearningHistory, session)

    async def get_by_user_id(self, user_id: int, limit: int = 100) -> list[LearningHistory]:
        stmt = (
            select(LearningHistory)
            .where(LearningHistory.user_id == user_id)
            .order_by(desc(LearningHistory.created_at))
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())


class RecommendationRepository(BaseRepository[Recommendation]):
    def __init__(self, session: AsyncSession):
        super().__init__(Recommendation, session)

    async def get_by_user_id(self, user_id: int, limit: int = 50) -> list[Recommendation]:
        stmt = (
            select(Recommendation)
            .where(Recommendation.user_id == user_id)
            .order_by(desc(Recommendation.priority_score))
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())


class ProgressReportRepository(BaseRepository[ProgressReport]):
    def __init__(self, session: AsyncSession):
        super().__init__(ProgressReport, session)

    async def get_by_user_id(self, user_id: int, limit: int = 20) -> list[ProgressReport]:
        stmt = (
            select(ProgressReport)
            .where(ProgressReport.user_id == user_id)
            .order_by(desc(ProgressReport.created_at))
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())


class CoachingSessionRepository(BaseRepository[CoachingSession]):
    def __init__(self, session: AsyncSession):
        super().__init__(CoachingSession, session)

    async def get_by_user_id(self, user_id: int, limit: int = 50) -> list[CoachingSession]:
        stmt = (
            select(CoachingSession)
            .where(CoachingSession.user_id == user_id)
            .order_by(desc(CoachingSession.created_at))
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
