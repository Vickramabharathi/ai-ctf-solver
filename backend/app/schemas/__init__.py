"""
============================================
Pydantic Schemas Package
============================================
Exposes request/response data contracts and validation schemas.
============================================
"""

from app.schemas.auth import LoginRequest, LogoutResponse, RefreshTokenRequest, TokenResponse
from app.schemas.challenge import (
    ChallengeCreate,
    ChallengeDetailResponse,
    ChallengeResponse,
    ChallengeUpdate,
)
from app.schemas.challenge_file import ChallengeFileResponse, FileUploadSummary
from app.schemas.common import APIResponse, PaginatedResponse, PaginationParams
from app.schemas.health import ComponentStatus, HealthResponse
from app.schemas.role import RoleCreate, RoleResponse
from app.schemas.user import UserCreate, UserResponse, UserUpdate
from app.schemas.workspace import (
    WorkspaceFileItem,
    WorkspaceFileListResponse,
    WorkspaceResetResponse,
    WorkspaceResponse,
)

__all__ = [
    "APIResponse",
    "PaginationParams",
    "PaginatedResponse",
    "RoleCreate",
    "RoleResponse",
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "LoginRequest",
    "TokenResponse",
    "RefreshTokenRequest",
    "LogoutResponse",
    "ComponentStatus",
    "HealthResponse",
    "ChallengeCreate",
    "ChallengeUpdate",
    "ChallengeResponse",
    "ChallengeDetailResponse",
    "ChallengeFileResponse",
    "FileUploadSummary",
    "WorkspaceResponse",
    "WorkspaceFileItem",
    "WorkspaceFileListResponse",
    "WorkspaceResetResponse",
]
