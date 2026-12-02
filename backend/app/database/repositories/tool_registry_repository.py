"""
============================================
ToolRegistry Repository
============================================
Data access layer for ToolRegistryModel entities.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.tool_registry_model import ToolRegistryModel
from app.database.repositories.base import BaseRepository


class ToolRegistryRepository(BaseRepository[ToolRegistryModel]):
    """Repository managing authorized security tools and execution constraints."""

    def __init__(self, session: AsyncSession):
        super().__init__(ToolRegistryModel, session)

    async def get_by_name(self, name: str) -> ToolRegistryModel | None:
        """Finds tool registration by tool name."""
        stmt = select(ToolRegistryModel).where(ToolRegistryModel.name == name.lower())
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def list_enabled(self) -> list[ToolRegistryModel]:
        """Lists all enabled tools."""
        stmt = select(ToolRegistryModel).where(ToolRegistryModel.is_enabled.is_(True))
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
