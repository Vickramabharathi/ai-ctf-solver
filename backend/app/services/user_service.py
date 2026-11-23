"""
============================================
User Management Service
============================================
Handles user profile fetching, updating, listing, and role administration.
============================================
"""

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import hash_password
from app.database.models.user import User
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.schemas.user import UserUpdate


class UserService:
    """Service handling user profile and administration logic."""

    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow

    async def get_user_by_id(self, user_id: int) -> User:
        """Retrieves user profile with roles by user ID."""
        async with self.uow:
            user = await self.uow.users.get_with_roles(user_id)
            if not user:
                raise NotFoundError("User", user_id=user_id)
            return user

    async def update_profile(
        self,
        user_id: int,
        user_update: UserUpdate,
        ip_address: str | None = None,
    ) -> User:
        """Updates user profile attributes (full_name, password)."""
        async with self.uow:
            user = await self.uow.users.get_with_roles(user_id)
            if not user:
                raise NotFoundError("User", user_id=user_id)

            updates: dict = {}
            if user_update.full_name is not None:
                updates["full_name"] = user_update.full_name.strip()
            if user_update.password is not None:
                updates["hashed_password"] = hash_password(user_update.password)

            if updates:
                await self.uow.users.update(user, **updates)
                await self.uow.audit_logs.log_action(
                    action="profile_updated",
                    resource="user",
                    user_id=user.id,
                    ip_address=ip_address,
                    details={"fields": list(updates.keys())},
                )
                await self.uow.commit()

            return user

    async def list_users(
        self,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[User], int]:
        """Lists users with pagination (Admin only)."""
        async with self.uow:
            users = await self.uow.users.list(skip=skip, limit=limit)
            total = await self.uow.users.count()
            # Eagerly load roles for each user
            full_users = []
            for u in users:
                user_with_roles = await self.uow.users.get_with_roles(u.id)
                full_users.append(user_with_roles or u)
            return full_users, total

    async def assign_role(
        self,
        user_id: int,
        role_name: str,
        ip_address: str | None = None,
    ) -> User:
        """Assigns a role to a user by role name."""
        async with self.uow:
            user = await self.uow.users.get_with_roles(user_id)
            if not user:
                raise NotFoundError("User", user_id=user_id)

            role = await self.uow.roles.get_by_name(role_name)
            if not role:
                raise NotFoundError("Role", role_name=role_name)

            if user.has_role(role_name):
                raise ConflictError(f"User already has role '{role_name}'")

            await self.uow.users.assign_role(user, role)
            await self.uow.audit_logs.log_action(
                action="role_assigned",
                resource="user_role",
                user_id=user.id,
                ip_address=ip_address,
                details={"role": role_name},
            )
            await self.uow.commit()

            updated_user = await self.uow.users.get_with_roles(user.id)
            return updated_user or user
