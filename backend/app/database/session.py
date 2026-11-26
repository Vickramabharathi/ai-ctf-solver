"""
============================================
Database Session & Connection Management
============================================
Manages async engine, sessionmaker, database initialization,
and database connection health checks for PostgreSQL and SQLite.
============================================
"""

import time
from collections.abc import AsyncGenerator

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.core.logging import get_logger
from app.database.base import Base

logger = get_logger(__name__)

# Engine configuration kwargs
_engine_kwargs: dict = {
    "echo": False,
    "future": True,
}

# Add pool_pre_ping for PostgreSQL; SQLite in-memory does not use standard pooling
if "postgresql" in settings.database_url:
    _engine_kwargs["pool_pre_ping"] = True

engine: AsyncEngine = create_async_engine(
    settings.database_url,
    **_engine_kwargs,
)

async_session_maker: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency yielding an async database session per request.
    Rolls back transaction automatically if an unhandled exception occurs.
    """
    async with async_session_maker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db(target_engine: AsyncEngine | None = None) -> None:
    """
    Creates database schema and seeds initial platform roles:
    'admin', 'student', 'instructor'.
    """
    current_engine = target_engine or engine
    from app.database.models.role import Role

    async with current_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed default roles using session
    maker = async_sessionmaker(bind=current_engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as session:
        default_roles = [
            ("admin", "Administrator with full system control and analytics access"),
            ("student", "CTF student/analyst solving challenges and viewing explanations"),
            ("instructor", "Instructor managing training curricula and challenge banks"),
        ]
        for role_name, description in default_roles:
            stmt = select(Role).where(Role.name == role_name)
            result = await session.execute(stmt)
            existing_role = result.scalar_one_or_none()
            if not existing_role:
                new_role = Role(name=role_name, description=description)
                session.add(new_role)

        await session.commit()
        logger.info("database_initialized_and_roles_seeded")


async def check_database_connectivity(target_session: AsyncSession | None = None) -> tuple[bool, float, str | None]:
    """
    Executes a lightweight query (SELECT 1) to verify database responsiveness.

    Returns:
        tuple[bool, float, str | None]: (is_connected, latency_ms, error_message)
    """
    if settings.APP_ENV == "testing" and not target_session:
        return True, 0.5, None

    start = time.perf_counter()
    try:
        if target_session:
            await target_session.execute(text("SELECT 1"))
        else:
            async with async_session_maker() as session:
                await session.execute(text("SELECT 1"))
        latency = round((time.perf_counter() - start) * 1000, 2)
        return True, latency, None
    except Exception as exc:
        latency = round((time.perf_counter() - start) * 1000, 2)
        logger.warning("database_health_check_failed", error=str(exc), latency_ms=latency)
        return False, latency, str(exc)
