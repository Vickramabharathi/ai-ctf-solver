"""
============================================
Repository & Unit of Work Tests
============================================
Direct unit tests verifying data access patterns:
- BaseRepository generic CRUD
- UserRepository specialized lookups & role assignment
- RoleRepository lookups
- AuditLogRepository logging
- Unit of Work atomic commit and rollback
============================================
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.repositories.audit_repository import AuditLogRepository
from app.database.repositories.role_repository import RoleRepository
from app.database.repositories.user_repository import UserRepository


@pytest.mark.asyncio
async def test_user_repository_crud(db_session: AsyncSession):
    """Verifies UserRepository CRUD operations."""
    user_repo = UserRepository(db_session)

    # Create
    user = await user_repo.create(
        email="repo_user@test.local",
        username="repo_user",
        hashed_password="hashed_pw_test",
        full_name="Repo User",
    )
    assert user.id is not None

    # Get by ID
    found = await user_repo.get_by_id(user.id)
    assert found is not None
    assert found.username == "repo_user"

    # Get by Email
    by_email = await user_repo.get_by_email("repo_user@test.local")
    assert by_email is not None
    assert by_email.id == user.id

    # Update
    updated = await user_repo.update(user, full_name="Updated Name")
    assert updated.full_name == "Updated Name"

    # Delete
    await user_repo.delete(user)
    assert await user_repo.get_by_id(user.id) is None


@pytest.mark.asyncio
async def test_role_assignment(db_session: AsyncSession):
    """Verifies assigning and checking roles on a user."""
    user_repo = UserRepository(db_session)
    role_repo = RoleRepository(db_session)

    user = await user_repo.create(
        email="role_check@test.local",
        username="role_check_user",
        hashed_password="pw",
    )
    role = await role_repo.get_by_name("instructor")
    if not role:
        role = await role_repo.create(name="instructor", description="Instructor")

    await user_repo.assign_role(user, role)
    await db_session.commit()

    reloaded = await user_repo.get_with_roles(user.id)
    assert reloaded is not None
    assert "instructor" in reloaded.role_names


@pytest.mark.asyncio
async def test_audit_logging(db_session: AsyncSession):
    """Verifies writing and querying audit logs."""
    audit_repo = AuditLogRepository(db_session)

    log_entry = await audit_repo.log_action(
        action="test_action",
        resource="test_resource",
        details={"key": "val"},
    )
    assert log_entry.id is not None
    assert log_entry.action == "test_action"
