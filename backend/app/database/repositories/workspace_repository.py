"""
============================================
Workspace Repository
============================================
Data access layer for Workspace records.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.workspace import Workspace
from app.database.repositories.base import BaseRepository


class WorkspaceRepository(BaseRepository[Workspace]):
    """Repository managing Challenge Workspaces."""

    def __init__(self, session: AsyncSession):
        super().__init__(Workspace, session)

    async def get_by_challenge_id(self, challenge_id: int) -> Workspace | None:
        """Finds the workspace associated with a challenge."""
        stmt = select(Workspace).where(Workspace.challenge_id == challenge_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
