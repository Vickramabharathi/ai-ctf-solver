"""
============================================
Tool Registry
============================================
Central registry maintaining all authorized cybersecurity tool plugins,
risk profiles, and schema factories.
============================================
"""

from typing import Any

from app.tools.base import BaseToolWrapper


class ToolRegistry:
    """Manages the catalog of pluggable cybersecurity tools."""

    _registry: dict[str, BaseToolWrapper] = {}

    @classmethod
    def register(cls, wrapper: BaseToolWrapper) -> None:
        """Registers a tool wrapper instance."""
        cls._registry[wrapper.name.lower()] = wrapper

    @classmethod
    def get(cls, name: str) -> BaseToolWrapper | None:
        """Retrieves a wrapper by its tool name."""
        return cls._registry.get(name.lower())

    @classmethod
    def list_all(cls) -> list[BaseToolWrapper]:
        """Returns all registered tool wrappers."""
        return list(cls._registry.values())

    @classmethod
    def list_by_category(cls, category: str) -> list[BaseToolWrapper]:
        """Filters registered tools by category."""
        cat_lower = category.lower()
        return [w for w in cls._registry.values() if w.category.lower() == cat_lower]

    @classmethod
    def get_tool_names(cls) -> set[str]:
        """Returns a set of all valid tool names for whitelist validation."""
        return set(cls._registry.keys())

    @classmethod
    def get_metadata_catalog(cls) -> list[dict[str, Any]]:
        """Returns metadata list for frontend and API presentation."""
        catalog = []
        for w in cls._registry.values():
            catalog.append(
                {
                    "name": w.name,
                    "category": w.category,
                    "description": w.description,
                    "risk_level": w.risk_level,
                    "default_timeout": w.default_timeout,
                    "docker_image": w.docker_image,
                    "network_enabled": w.network_enabled,
                    "allowed_args": w.allowed_args,
                    "forbidden_args": w.forbidden_args,
                }
            )
        return sorted(catalog, key=lambda x: x["name"])
