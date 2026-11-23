"""
============================================
Workspace Schemas
============================================
Request and response models for challenge workspaces and file listings.
============================================
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class WorkspaceResponse(BaseModel):
    """Public representation of a Challenge Workspace."""

    id: int
    challenge_id: int
    workspace_dir: str
    status: str
    total_size_bytes: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WorkspaceFileItem(BaseModel):
    """Represents a file or directory within a challenge workspace."""

    name: str
    relative_path: str
    size_bytes: int
    section: str  # uploads | analysis | output | logs | reports | artifacts
    is_dir: bool


class WorkspaceFileListResponse(BaseModel):
    """Directory tree listing of a challenge workspace."""

    challenge_id: int
    sections: dict[str, list[WorkspaceFileItem]]
    total_files: int
    total_size_bytes: int


class WorkspaceResetResponse(BaseModel):
    """Response returned upon resetting workspace directories."""

    challenge_id: int
    message: str = "Workspace directories cleared and reset successfully."
    reset_at: datetime
