"""
============================================
Database Dependencies
============================================
FastAPI dependency injectors for database sessions and Unit of Work.
============================================
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.repositories.unit_of_work import SqlAlchemyUnitOfWork
from app.database.session import async_session_maker, get_async_session


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency providing a scoped async database session."""
    async for session in get_async_session():
        yield session


def get_uow() -> SqlAlchemyUnitOfWork:
    """Dependency providing a Unit of Work instance for business transactions."""
    return SqlAlchemyUnitOfWork(async_session_maker)
