"""
============================================
Plugin Repository
============================================
Data access layer for PluginModel entities.
Supports listing registered plugins, filtering by category, and toggling states.
============================================
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.plugin_model import PluginModel
from app.database.repositories.base import BaseRepository


class PluginRepository(BaseRepository[PluginModel]):
    """Repository managing registered analysis plugins."""

    def __init__(self, session: AsyncSession):
        super().__init__(PluginModel, session)

    async def get_by_name(self, name: str) -> PluginModel | None:
        """Finds a plugin by its unique identifier name."""
        stmt = select(PluginModel).where(PluginModel.name == name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_enabled(self) -> list[PluginModel]:
        """Lists all active and enabled analysis plugins."""
        stmt = select(PluginModel).where(PluginModel.enabled.is_(True))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_by_category(self, category: str) -> list[PluginModel]:
        """Lists plugins belonging to a specific category."""
        stmt = select(PluginModel).where(PluginModel.category == category)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
