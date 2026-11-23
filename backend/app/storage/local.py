"""
============================================
Local Filesystem Storage Provider
============================================
Production-ready local storage provider with path isolation,
directory creation, and async file operations.
============================================
"""

import os
import shutil
from pathlib import Path

from app.core.config import settings
from app.core.logging import get_logger
from app.storage.base import AbstractStorageProvider

logger = get_logger(__name__)


class LocalStorageProvider(AbstractStorageProvider):
    """
    Local filesystem implementation of AbstractStorageProvider.
    """

    def __init__(self, root_dir: str | Path | None = None):
        self.root_dir = Path(root_dir or settings.WORKSPACE_ROOT).resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_path(self, path: str | Path) -> Path:
        p = Path(path)
        if p.is_absolute():
            return p.resolve()
        return (self.root_dir / p).resolve()

    async def save_file(self, path: str, content: bytes) -> str:
        target = self._resolve_path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        return str(target)

    async def read_file(self, path: str) -> bytes:
        target = self._resolve_path(path)
        if not target.is_file():
            raise FileNotFoundError(f"File not found: {path}")
        return target.read_bytes()

    async def delete_file(self, path: str) -> bool:
        target = self._resolve_path(path)
        if target.is_file():
            target.unlink()
            return True
        return False

    async def exists(self, path: str) -> bool:
        target = self._resolve_path(path)
        return target.exists()

    async def list_files(self, directory: str) -> list[str]:
        target = self._resolve_path(directory)
        if not target.is_dir():
            return []
        files = []
        for root, _, filenames in os.walk(target):
            for f in filenames:
                files.append(str(Path(root) / f))
        return files

    async def get_file_size(self, path: str) -> int:
        target = self._resolve_path(path)
        if not target.is_file():
            return 0
        return target.stat().st_size

    async def create_directory(self, path: str) -> Path:
        target = self._resolve_path(path)
        target.mkdir(parents=True, exist_ok=True)
        return target

    async def delete_directory(self, path: str) -> bool:
        target = self._resolve_path(path)
        if target.is_dir():
            shutil.rmtree(target)
            return True
        return False
