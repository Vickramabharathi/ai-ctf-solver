"""
============================================
Plugin Service
============================================
Manages plugin database synchronization, lifecycle, cataloging,
and enable/disable configuration for static analyzers.
============================================
"""

import structlog

from app.analysis.registry import analyzer_registry
from app.database.models.plugin_model import PluginModel
from app.database.repositories.unit_of_work import AbstractUnitOfWork

logger = structlog.get_logger(__name__)


class PluginService:
    """Service managing static analyzer plugins and database catalog state."""

    @classmethod
    async def sync_registry_with_db(cls, uow: AbstractUnitOfWork) -> list[PluginModel]:
        """
        Ensures all registered plugins in memory exist in the database catalog.
        Creates missing plugin catalog entries without overwriting existing enabled flags.
        """
        registered = analyzer_registry.list_all()
        synced: list[PluginModel] = []

        for p in registered:
            existing = await uow.plugins.get_by_name(p.name)
            if not existing:
                created = await uow.plugins.create(
                    name=p.name,
                    version=p.version,
                    description=p.description or f"{p.name.capitalize()} Analysis Plugin",
                    category=p.category,
                    enabled=True,
                    author=p.author,
                )
                synced.append(created)
                logger.info("Synchronized new plugin to database", plugin=p.name)
            else:
                synced.append(existing)

        return synced

    @classmethod
    async def list_plugins(cls, uow: AbstractUnitOfWork) -> list[PluginModel]:
        """Returns all registered plugins from database catalog."""
        await cls.sync_registry_with_db(uow)
        return await uow.plugins.list(limit=100)

    @classmethod
    async def toggle_plugin(
        cls, uow: AbstractUnitOfWork, plugin_name: str, enabled: bool
    ) -> PluginModel | None:
        """Enables or disables an analysis plugin."""
        plugin = await uow.plugins.get_by_name(plugin_name)
        if plugin:
            return await uow.plugins.update(plugin, enabled=enabled)
        return None
