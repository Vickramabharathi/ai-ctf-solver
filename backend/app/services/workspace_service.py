"""
============================================
Workspace Service
============================================
Manages the physical disk lifecycle of challenge workspaces:
- Creating isolated directory structures:
  /workspaces/challenge_{id}/
    ├── uploads/
    ├── analysis/
    ├── output/
    ├── logs/
    ├── reports/
    └── artifacts/
- Resetting, listing, and cleaning up workspaces.
============================================
"""

import os
import shutil
import time
from pathlib import Path

from app.core.config import settings
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.database.models.workspace import Workspace
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.schemas.workspace import WorkspaceFileItem, WorkspaceFileListResponse

logger = get_logger(__name__)

WORKSPACE_SECTIONS = ["uploads", "analysis", "output", "logs", "reports", "artifacts"]


class WorkspaceService:
    """Service managing challenge directory structures and lifecycle."""

    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow
        self.root = Path(settings.WORKSPACE_ROOT).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def get_workspace_dir(self, challenge_id: int) -> Path:
        """Computes the canonical path for a challenge workspace."""
        folder_name = f"challenge_{challenge_id:04d}"
        return (self.root / folder_name).resolve()

    async def create_workspace(self, challenge_id: int) -> Workspace:
        """
        Creates physical workspace folders on disk and creates the Workspace ORM record.
        """
        workspace_path = self.get_workspace_dir(challenge_id)
        workspace_path.mkdir(parents=True, exist_ok=True)

        # Create all designated subdirectories
        for section in WORKSPACE_SECTIONS:
            (workspace_path / section).mkdir(parents=True, exist_ok=True)

        async with self.uow:
            existing = await self.uow.workspaces.get_by_challenge_id(challenge_id)
            if existing:
                return existing

            workspace = await self.uow.workspaces.create(
                challenge_id=challenge_id,
                workspace_dir=str(workspace_path),
                status="ready",
                total_size_bytes=0,
            )
            await self.uow.commit()

            logger.info("workspace_created", challenge_id=challenge_id, path=str(workspace_path))
            return workspace

    async def reset_workspace(self, challenge_id: int) -> bool:
        """
        Empties analysis, output, logs, and reports directories while preserving uploads.
        """
        workspace_path = self.get_workspace_dir(challenge_id)
        if not workspace_path.exists():
            raise NotFoundError("Workspace", challenge_id=challenge_id)

        # Clear volatile subdirectories
        volatile_sections = ["analysis", "output", "logs", "reports", "artifacts"]
        for section in volatile_sections:
            sec_dir = workspace_path / section
            if sec_dir.exists():
                shutil.rmtree(sec_dir)
            sec_dir.mkdir(parents=True, exist_ok=True)

        async with self.uow:
            ws = await self.uow.workspaces.get_by_challenge_id(challenge_id)
            if ws:
                await self.uow.workspaces.update(ws, status="ready")
                await self.uow.commit()

        logger.info("workspace_reset", challenge_id=challenge_id)
        return True

    async def delete_workspace(self, challenge_id: int) -> bool:
        """Deletes workspace folder from disk completely."""
        workspace_path = self.get_workspace_dir(challenge_id)
        if workspace_path.exists():
            shutil.rmtree(workspace_path)
            logger.info("workspace_deleted_from_disk", challenge_id=challenge_id)
            return True
        return False

    async def list_workspace_files(self, challenge_id: int) -> WorkspaceFileListResponse:
        """
        Inspects the workspace and categorizes all files by section.
        """
        workspace_path = self.get_workspace_dir(challenge_id)
        if not workspace_path.exists():
            raise NotFoundError("Workspace", challenge_id=challenge_id)

        sections_dict: dict[str, list[WorkspaceFileItem]] = {sec: [] for sec in WORKSPACE_SECTIONS}
        total_files = 0
        total_size = 0

        for section in WORKSPACE_SECTIONS:
            sec_path = workspace_path / section
            if not sec_path.exists():
                continue

            for root, dirs, files in os.walk(sec_path):
                for d in dirs:
                    d_path = Path(root) / d
                    rel_p = str(d_path.relative_to(sec_path))
                    sections_dict[section].append(
                        WorkspaceFileItem(
                            name=d,
                            relative_path=rel_p,
                            size_bytes=0,
                            section=section,
                            is_dir=True,
                        )
                    )
                for f in files:
                    f_path = Path(root) / f
                    size = f_path.stat().st_size
                    rel_p = str(f_path.relative_to(sec_path))
                    sections_dict[section].append(
                        WorkspaceFileItem(
                            name=f,
                            relative_path=rel_p,
                            size_bytes=size,
                            section=section,
                            is_dir=False,
                        )
                    )
                    total_files += 1
                    total_size += size

        return WorkspaceFileListResponse(
            challenge_id=challenge_id,
            sections=sections_dict,
            total_files=total_files,
            total_size_bytes=total_size,
        )

    def cleanup_old_workspaces(self, max_age_days: int = 30) -> int:
        """Deletes workspaces exceeding max age."""
        now = time.time()
        max_age_seconds = max_age_days * 86400
        cleaned = 0

        if not self.root.exists():
            return 0

        for item in self.root.iterdir():
            if item.is_dir() and item.name.startswith("challenge_"):
                mtime = item.stat().st_mtime
                if now - mtime > max_age_seconds:
                    shutil.rmtree(item)
                    cleaned += 1
        return cleaned
