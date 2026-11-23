"""
============================================
Artifact Repository
============================================
Data access layer for generated and extracted Artifacts.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.artifact import Artifact
from app.database.repositories.base import BaseRepository


class ArtifactRepository(BaseRepository[Artifact]):
    """Repository managing challenge artifacts."""

    def __init__(self, session: AsyncSession):
        super().__init__(Artifact, session)

    async def get_by_challenge_id(self, challenge_id: int) -> list[Artifact]:
        """Lists all artifacts associated with a challenge."""
        stmt = (
            select(Artifact)
            .where(Artifact.challenge_id == challenge_id)
            .order_by(Artifact.id.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
