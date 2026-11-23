"""
============================================
Storage Package
============================================
Exposes storage providers and dependency helper.
============================================
"""

from app.storage.base import AbstractStorageProvider
from app.storage.local import LocalStorageProvider


def get_storage_provider() -> AbstractStorageProvider:
    """Returns the configured storage provider (defaults to LocalStorageProvider)."""
    return LocalStorageProvider()


__all__ = ["AbstractStorageProvider", "LocalStorageProvider", "get_storage_provider"]
