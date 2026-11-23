"""
============================================
User Repository
============================================
Specialized repository for User queries, role assignments,
and eager-loading relationships.
============================================
"""

from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models.role import Role
from app.database.models.user import User
from app.database.models.user_role import UserRole
from app.database.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository handling User persistence and relations."""

    def __init__(self, session: AsyncSession):
        super().__init__(User, session)

    async def get_by_email(self, email: str) -> User | None:
        """Finds a user by email address (case-insensitive)."""
        stmt = (
            select(User)
            .where(User.email == email.lower().strip())
            .options(selectinload(User.user_roles).selectinload(UserRole.role))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        """Finds a user by username (case-insensitive)."""
        stmt = (
            select(User)
            .where(User.username == username.strip())
            .options(selectinload(User.user_roles).selectinload(UserRole.role))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_with_roles(self, user_id: int) -> User | None:
        """Fetches a user by ID with all assigned roles eagerly loaded."""
        stmt = (
            select(User)
            .where(User.id == user_id)
            .options(selectinload(User.user_roles).selectinload(UserRole.role))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def assign_role(self, user: User, role: Role) -> UserRole:
        """Assigns a role to a user if not already assigned."""
        stmt = select(UserRole).where(
            UserRole.user_id == user.id,
            UserRole.role_id == role.id,
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()
        if existing:
            return existing

        user_role = UserRole(
            user_id=user.id,
            role_id=role.id,
            assigned_at=datetime.now(UTC),
        )
        self.session.add(user_role)
        await self.session.flush()
        return user_role

    async def remove_role(self, user: User, role: Role) -> None:
        """Revokes a role from a user."""
        stmt = delete(UserRole).where(
            UserRole.user_id == user.id,
            UserRole.role_id == role.id,
        )
        await self.session.execute(stmt)
        await self.session.flush()
