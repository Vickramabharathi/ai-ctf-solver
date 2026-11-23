"""
============================================
Storage Abstraction Layer
============================================
Defines the abstract interface for storage providers,
enabling seamless swapping between Local Filesystem,
AWS S3, MinIO, or Azure Blob storage.
============================================
"""

from abc import ABC, abstractmethod
from pathlib import Path


class AbstractStorageProvider(ABC):
    """
    Abstract interface for object/file storage providers.
    """

    @abstractmethod
    async def save_file(self, path: str, content: bytes) -> str:
        """Saves bytes content to the specified relative or absolute path."""
        raise NotImplementedError

    @abstractmethod
    async def read_file(self, path: str) -> bytes:
        """Reads file content as bytes."""
        raise NotImplementedError

    @abstractmethod
    async def delete_file(self, path: str) -> bool:
        """Deletes a single file. Returns True if deleted, False if not found."""
        raise NotImplementedError

    @abstractmethod
    async def exists(self, path: str) -> bool:
        """Checks if a file or directory exists."""
        raise NotImplementedError

    @abstractmethod
    async def list_files(self, directory: str) -> list[str]:
        """Lists files inside a directory."""
        raise NotImplementedError

    @abstractmethod
    async def get_file_size(self, path: str) -> int:
        """Returns file size in bytes."""
        raise NotImplementedError

    @abstractmethod
    async def create_directory(self, path: str) -> Path:
        """Creates directory and necessary parent paths."""
        raise NotImplementedError

    @abstractmethod
    async def delete_directory(self, path: str) -> bool:
        """Deletes directory and all contents recursively."""
        raise NotImplementedError
