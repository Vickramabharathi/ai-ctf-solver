"""
============================================
Challenge Schemas
============================================
Request/response schemas and validation models for Challenge CRUD operations.
============================================
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.challenge_file import ChallengeFileResponse
from app.schemas.workspace import WorkspaceResponse


class ChallengeBase(BaseModel):
    """Base fields shared across Challenge schemas."""

    title: str = Field(..., min_length=2, max_length=200, description="Challenge name")
    description: str | None = Field(None, description="Detailed problem statement or scenario")
    difficulty: str = Field(
        default="medium",
        description="Difficulty rating: easy | medium | hard | insane",
    )
    expected_category: str = Field(
        default="misc",
        description="Category: web | crypto | forensics | reverse | pwn | osint | misc",
    )
    author: str | None = Field(None, max_length=100, description="Author or creator")
    source_platform: str | None = Field(
        None, max_length=100, description="Platform source e.g. HackTheBox, TryHackMe, PicoCTF"
    )
    tags: list[str] = Field(default_factory=list, description="Search and categorization tags")
    points: int = Field(default=100, ge=1, le=10000, description="Point value for the challenge")


class ChallengeCreate(ChallengeBase):
    """Payload for creating a new challenge."""
    pass


class ChallengeUpdate(BaseModel):
    """Payload for updating an existing challenge (all fields optional)."""

    title: str | None = Field(None, min_length=2, max_length=200)
    description: str | None = None
    difficulty: str | None = None
    expected_category: str | None = None
    author: str | None = None
    source_platform: str | None = None
    tags: list[str] | None = None
    points: int | None = Field(None, ge=1, le=10000)


class ChallengeResponse(ChallengeBase):
    """Public summary representation of a Challenge."""

    id: int
    created_by_id: int | None
    created_at: datetime
    files_count: int = 0
    has_workspace: bool = False

    model_config = ConfigDict(from_attributes=True)


class ChallengeDetailResponse(ChallengeBase):
    """Detailed representation of a Challenge including files and workspace status."""

    id: int
    created_by_id: int | None
    created_at: datetime
    files: list[ChallengeFileResponse] = Field(default_factory=list)
    workspace: WorkspaceResponse | None = None

    model_config = ConfigDict(from_attributes=True)
