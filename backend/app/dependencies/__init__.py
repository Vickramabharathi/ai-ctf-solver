"""
============================================
Dependencies Package
============================================
Exposes FastAPI dependencies for authentication, RBAC,
database sessions, and Unit of Work.
============================================
"""

from app.dependencies.auth import (
    get_current_active_user,
    get_current_user,
    require_admin,
    require_role,
    require_student,
)
from app.dependencies.database import get_db_session, get_uow

__all__ = [
    "get_db_session",
    "get_uow",
    "get_current_user",
    "get_current_active_user",
    "require_role",
    "require_admin",
    "require_student",
]
