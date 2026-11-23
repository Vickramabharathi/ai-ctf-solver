"""
============================================
Authentication & RBAC Dependencies
============================================
Provides:
1. get_current_user: Validates Bearer token and resolves User model.
2. get_current_active_user: Asserts user is not disabled.
3. require_role: Role-Based Access Control dependency factory.
4. require_admin: Shortcut for admin role enforcement.
5. require_student: Shortcut for student role enforcement.
============================================
"""

from collections.abc import Callable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import decode_token
from app.database.models.user import User
from app.database.repositories.unit_of_work import SqlAlchemyUnitOfWork
from app.dependencies.database import get_uow

# OAuth2 scheme configured for OpenAPI Swagger documentation
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login",
    auto_error=False,
)


async def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> User:
    """
    Validates JWT Bearer token and returns the authenticated User entity with roles.
    """
    if not token:
        raise AuthenticationError("Authorization header missing or invalid Bearer token")

    payload = decode_token(token)
    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type. Expected access token.")

    user_id_raw = payload.get("sub")
    if not user_id_raw:
        raise AuthenticationError("Token payload missing subject identifier")

    try:
        user_id = int(user_id_raw)
    except ValueError as exc:
        raise AuthenticationError("Invalid subject identifier in token") from exc

    async with uow:
        user = await uow.users.get_with_roles(user_id)
        if not user:
            raise AuthenticationError("User not found or deleted")
        return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Ensures the current user is active.
    """
    if not current_user.is_active:
        raise AuthorizationError("User account is inactive. Contact an administrator.")
    return current_user


def require_role(role_name: str) -> Callable:
    """
    Factory creating a dependency that verifies the user possesses a required role.

    Usage:
        @router.get("/admin/users", dependencies=[Depends(require_role("admin"))])
    """

    async def role_checker(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        if not current_user.has_role(role_name):
            raise AuthorizationError(
                f"Action requires '{role_name}' role. Your roles: {current_user.role_names}"
            )
        return current_user

    return role_checker


# Convenient pre-configured role dependencies
require_admin = require_role("admin")
require_student = require_role("student")
