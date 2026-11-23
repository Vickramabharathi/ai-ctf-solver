"""
============================================
Unit of Work (UoW) Pattern
============================================
Maintains a list of repositories affected by a business transaction
and coordinates the writing out of changes and atomic commits.
============================================
"""

from abc import ABC, abstractmethod

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database.repositories.audit_repository import AuditLogRepository
from app.database.repositories.role_repository import RoleRepository
from app.database.repositories.user_repository import UserRepository
from app.database.session import async_session_maker


class AbstractUnitOfWork(ABC):
    """Abstract interface defining the Unit of Work contracts."""

    users: UserRepository
    roles: RoleRepository
    audit_logs: AuditLogRepository

    async def __aenter__(self) -> "AbstractUnitOfWork":
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type is not None:
            await self.rollback()
        else:
            await self.commit()

    @abstractmethod
    async def commit(self) -> None:
        """Commits all pending database transactions."""
        raise NotImplementedError

    @abstractmethod
    async def rollback(self) -> None:
        """Rolls back all pending database transactions."""
        raise NotImplementedError


class SqlAlchemyUnitOfWork(AbstractUnitOfWork):
    """
    Concrete SQLAlchemy implementation of the Unit of Work pattern.
    Provides atomic transactions across multiple repositories.
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession] | None = None):
        self._session_factory = session_factory or async_session_maker
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self._session = self._session_factory()
        self.users = UserRepository(self._session)
        self.roles = RoleRepository(self._session)
        self.audit_logs = AuditLogRepository(self._session)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        try:
            if exc_type is not None:
                await self.rollback()
            else:
                await self.commit()
        finally:
            if self._session:
                await self._session.close()

    async def commit(self) -> None:
        if self._session:
            await self._session.commit()

    async def rollback(self) -> None:
        if self._session:
            await self._session.rollback()
