"""
============================================
Tool Registry Service
============================================
Provides lookup, filtering, and synchronization of registered security tools.
============================================
"""

from app.tools.base import BaseToolWrapper
from app.tools.registry import ToolRegistry


class ToolRegistryService:
    """Service interface to query and manage registered cybersecurity tools."""

    @staticmethod
    def get_tool(tool_name: str) -> BaseToolWrapper | None:
        """Retrieves a registered tool wrapper by name."""
        return ToolRegistry.get(tool_name)

    @staticmethod
    def get_allowed_tool_names() -> set[str]:
        """Returns the whitelist of registered tool names."""
        return ToolRegistry.get_tool_names()

    @staticmethod
    def list_catalog() -> list[dict]:
        """Returns full metadata catalog for all registered tools."""
        return ToolRegistry.get_metadata_catalog()

    @staticmethod
    def list_by_category(category: str) -> list[BaseToolWrapper]:
        """Filters tool wrappers by category."""
        return ToolRegistry.list_by_category(category)
