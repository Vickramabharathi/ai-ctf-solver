"""
============================================
Analyzer Registry
============================================
Central registry managing all static analysis plugins.
Implements the Registry and Strategy patterns.
Supports dynamic plugin registration, discovery, and file-type filtering.
============================================
"""


import structlog

from app.analysis.base import BasePlugin, FileIntelligence

logger = structlog.get_logger(__name__)


class AnalyzerRegistry:
    """
    Thread-safe catalog of analysis plugins.
    """

    def __init__(self) -> None:
        self._plugins: dict[str, BasePlugin] = {}

    def register(self, plugin_cls: type[BasePlugin]) -> None:
        """Instantiates and registers an analysis plugin class."""
        instance = plugin_cls()
        self._plugins[instance.name] = instance
        logger.debug(
            "Registered static analysis plugin",
            name=instance.name,
            version=instance.version,
            category=instance.category,
        )

    def unregister(self, name: str) -> None:
        """Removes a plugin from the registry by name."""
        if name in self._plugins:
            del self._plugins[name]

    def get(self, name: str) -> BasePlugin | None:
        """Retrieves a registered plugin instance by its unique name."""
        return self._plugins.get(name)

    def list_all(self) -> list[BasePlugin]:
        """Returns all registered plugin instances."""
        return list(self._plugins.values())

    def list_by_category(self, category: str) -> list[BasePlugin]:
        """Filters registered plugins by their category."""
        return [p for p in self._plugins.values() if p.category == category]

    def get_applicable_plugins(self, file_info: FileIntelligence) -> list[BasePlugin]:
        """
        Returns all registered plugins that support analyzing the specified file.
        """
        applicable: list[BasePlugin] = []
        for plugin in self._plugins.values():
            try:
                if plugin.supports_file(file_info):
                    applicable.append(plugin)
            except Exception as e:
                logger.warning(
                    "Error checking plugin file support",
                    plugin=plugin.name,
                    file=file_info.filename,
                    error=str(e),
                )
        return applicable


# Global singleton registry
analyzer_registry = AnalyzerRegistry()
