"""
============================================
Database Models Package
============================================
Exposes all ORM models for easy imports and Alembic autogenerate discovery.
============================================
"""

from app.database.base import Base
from app.database.models.artifact import Artifact
from app.database.models.audit_log import AuditLog
from app.database.models.challenge import Challenge
from app.database.models.challenge_file import ChallengeFile
from app.database.models.role import Role
from app.database.models.user import User
from app.database.models.user_role import UserRole
from app.database.models.workspace import Workspace

__all__ = [
    "Base",
    "User",
    "Role",
    "UserRole",
    "AuditLog",
    "Challenge",
    "ChallengeFile",
    "Workspace",
    "Artifact",
]
