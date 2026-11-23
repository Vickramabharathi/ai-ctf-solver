"""
============================================
Challenge Repository
============================================
Data access layer for Challenge entities with filtering,
search, and eager loading of workspace and files.
============================================
"""

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models.challenge import Challenge
from app.database.repositories.base import BaseRepository


class ChallengeRepository(BaseRepository[Challenge]):
    """Repository handling Challenge queries."""

    def __init__(self, session: AsyncSession):
        super().__init__(Challenge, session)

    async def get_with_relations(self, challenge_id: int) -> Challenge | None:
        """Fetches a challenge with files and workspace eagerly loaded."""
        stmt = (
            select(Challenge)
            .where(Challenge.id == challenge_id)
            .options(
                selectinload(Challenge.files),
                selectinload(Challenge.workspace),
                selectinload(Challenge.artifacts),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_challenges(
        self,
        skip: int = 0,
        limit: int = 50,
        category: str | None = None,
        difficulty: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Challenge], int]:
        """
        Filters challenges by category, difficulty, and text search (title/tags).
        Returns paginated list and total count.
        """
        stmt = select(Challenge).options(
            selectinload(Challenge.files),
            selectinload(Challenge.workspace),
        )
        count_stmt = select(func.count()).select_from(Challenge)

        filters = []
        if category:
            filters.append(Challenge.expected_category == category.lower().strip())
        if difficulty:
            filters.append(Challenge.difficulty == difficulty.lower().strip())
        if search:
            search_term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Challenge.title.ilike(search_term),
                    Challenge.description.ilike(search_term),
                )
            )

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total_res = await self.session.execute(count_stmt)
        total = total_res.scalar() or 0

        stmt = stmt.order_by(Challenge.id.desc()).offset(skip).limit(limit)
        items_res = await self.session.execute(stmt)
        items = list(items_res.scalars().all())

        return items, total
