"""
============================================
Role Repository
============================================
Handles Role queries and lookups.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.role import Role
from app.database.repositories.base import BaseRepository


class RoleRepository(BaseRepository[Role]):
    """Repository handling Role lookups."""

    def __init__(self, session: AsyncSession):
        super().__init__(Role, session)

    async def get_by_name(self, name: str) -> Role | None:
        """Finds a role by its unique name (e.g. 'admin', 'student')."""
        stmt = select(Role).where(Role.name == name.lower().strip())
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all_roles(self) -> list[Role]:
        """Returns all registered roles in the system."""
        stmt = select(Role).order_by(Role.id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
