"""
============================================
ChallengeFile Repository
============================================
Data access layer for ChallengeFile entities.
Handles file listings and hash-based duplicate detection.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.challenge_file import ChallengeFile
from app.database.repositories.base import BaseRepository


class ChallengeFileRepository(BaseRepository[ChallengeFile]):
    """Repository managing challenge files."""

    def __init__(self, session: AsyncSession):
        super().__init__(ChallengeFile, session)

    async def get_by_challenge_id(self, challenge_id: int) -> list[ChallengeFile]:
        """Lists all files uploaded for a specific challenge."""
        stmt = (
            select(ChallengeFile)
            .where(ChallengeFile.challenge_id == challenge_id)
            .order_by(ChallengeFile.id.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_by_challenge(self, challenge_id: int) -> list[ChallengeFile]:
        """Alias for get_by_challenge_id."""
        return await self.get_by_challenge_id(challenge_id)

    async def get_by_sha256(self, challenge_id: int, sha256: str) -> ChallengeFile | None:
        """Finds if a file with identical SHA-256 already exists for this challenge."""
        stmt = select(ChallengeFile).where(
            ChallengeFile.challenge_id == challenge_id,
            ChallengeFile.sha256 == sha256,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
