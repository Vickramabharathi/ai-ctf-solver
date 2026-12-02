"""
============================================
Pytest Fixtures & Test Setup
============================================
Configures an isolated in-memory SQLite async test database,
seeds initial roles, and provides pre-authenticated API clients.
============================================
"""

import os
import shutil
import tempfile
from collections.abc import AsyncGenerator
from pathlib import Path

# Set test environment BEFORE importing any app modules
os.environ["APP_ENV"] = "testing"
os.environ.setdefault("RATE_LIMIT_REQUESTS_PER_MINUTE", "2000")

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.database.base import Base
from app.database.models.role import Role
from app.database.models.user import User
from app.database.repositories.unit_of_work import SqlAlchemyUnitOfWork
from app.dependencies.auth import get_uow
from app.dependencies.database import get_async_session
from app.main import app

# In-memory async SQLite engine for lightning fast and isolated testing
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DB_URL,
    echo=False,
    future=True,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_database():
    """Creates database schema, default roles, and isolated test workspace."""
    test_workspaces = tempfile.mkdtemp(prefix="test_workspaces_")
    orig_workspace_root = settings.WORKSPACE_ROOT
    settings.WORKSPACE_ROOT = test_workspaces

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed default roles
    async with TestingSessionLocal() as session:
        for r_name in ["admin", "student", "instructor"]:
            session.add(Role(name=r_name, description=f"{r_name} role"))
        await session.commit()

    yield

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()

    settings.WORKSPACE_ROOT = orig_workspace_root
    if Path(test_workspaces).exists():
        shutil.rmtree(test_workspaces, ignore_errors=True)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Yields a database session with transaction rollback after each test."""
    async with TestingSessionLocal() as session:
        yield session


def get_test_uow() -> SqlAlchemyUnitOfWork:
    return SqlAlchemyUnitOfWork(TestingSessionLocal)


async def override_get_async_session() -> AsyncGenerator[AsyncSession, None]:
    async with TestingSessionLocal() as session:
        yield session


# Apply FastAPI dependency overrides for tests
app.dependency_overrides[get_uow] = get_test_uow
app.dependency_overrides[get_async_session] = override_get_async_session


@pytest.fixture
def client() -> TestClient:
    """Standard TestClient communicating with FastAPI."""
    return TestClient(app)


@pytest_asyncio.fixture
async def seeded_admin_user() -> User:
    """Creates and returns an active admin user for RBAC tests."""
    uow = SqlAlchemyUnitOfWork(TestingSessionLocal)
    async with uow:
        existing = await uow.users.get_by_username("admin_test")
        if existing:
            return existing

        admin_user = await uow.users.create(
            email="admin_test@ctfsolver.com",
            username="admin_test",
            hashed_password=hash_password("AdminPass123!"),
            full_name="Admin Tester",
            is_active=True,
            is_verified=True,
        )
        admin_role = await uow.roles.get_by_name("admin")
        if admin_role:
            await uow.users.assign_role(admin_user, admin_role)
        await uow.commit()

        return await uow.users.get_with_roles(admin_user.id)


@pytest_asyncio.fixture
async def seeded_student_user() -> User:
    """Creates and returns an active student user for RBAC tests."""
    uow = SqlAlchemyUnitOfWork(TestingSessionLocal)
    async with uow:
        existing = await uow.users.get_by_username("student_test")
        if existing:
            return existing

        student_user = await uow.users.create(
            email="student_test@ctfsolver.com",
            username="student_test",
            hashed_password=hash_password("StudentPass123!"),
            full_name="Student Tester",
            is_active=True,
            is_verified=True,
        )
        student_role = await uow.roles.get_by_name("student")
        if student_role:
            await uow.users.assign_role(student_user, student_role)
        await uow.commit()

        return await uow.users.get_with_roles(student_user.id)


@pytest.fixture
def admin_headers(seeded_admin_user: User) -> dict[str, str]:
    """Authorization header with valid Admin JWT token."""
    token = create_access_token(subject=seeded_admin_user.id, roles=seeded_admin_user.role_names)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_token_headers(admin_headers: dict[str, str]) -> dict[str, str]:
    """Alias for admin_headers."""
    return admin_headers


@pytest.fixture
def student_headers(seeded_student_user: User) -> dict[str, str]:
    """Authorization header with valid Student JWT token."""
    token = create_access_token(subject=seeded_student_user.id, roles=seeded_student_user.role_names)
    return {"Authorization": f"Bearer {token}"}
