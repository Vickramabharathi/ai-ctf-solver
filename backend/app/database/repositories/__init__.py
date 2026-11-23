"""
============================================
Repositories Package
============================================
Exposes generic base repository and concrete domain repositories
along with the Unit of Work.
============================================
"""

from app.database.repositories.audit_repository import AuditLogRepository
from app.database.repositories.base import BaseRepository
from app.database.repositories.role_repository import RoleRepository
from app.database.repositories.unit_of_work import AbstractUnitOfWork, SqlAlchemyUnitOfWork
from app.database.repositories.user_repository import UserRepository

__all__ = [
    "BaseRepository",
    "UserRepository",
    "RoleRepository",
    "AuditLogRepository",
    "AbstractUnitOfWork",
    "SqlAlchemyUnitOfWork",
]
