"""
============================================
Authentication Service
============================================
Encapsulates all authentication workflows:
- User registration with default 'student' role
- Login verification & JWT issuance
- Refresh token validation & rotation
- Audit logging for security events
============================================
"""

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.database.models.user import User
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.schemas.auth import LoginRequest, LogoutResponse, TokenResponse
from app.schemas.user import UserCreate

logger = get_logger(__name__)


class AuthService:
    """Service handling user authentication and token management."""

    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow

    async def register(
        self,
        user_in: UserCreate,
        ip_address: str | None = None,
    ) -> User:
        """
        Registers a new user account.
        Ensures email and username uniqueness.
        Assigns the default 'student' role.
        """
        async with self.uow:
            # Check for email conflicts
            existing_email = await self.uow.users.get_by_email(user_in.email)
            if existing_email:
                raise ConflictError("A user with this email address already exists")

            # Check for username conflicts
            existing_username = await self.uow.users.get_by_username(user_in.username)
            if existing_username:
                raise ConflictError("A user with this username already exists")

            # Hash plain-text password using bcrypt
            hashed_pwd = hash_password(user_in.password)

            # Create user entity
            user = await self.uow.users.create(
                email=user_in.email.lower().strip(),
                username=user_in.username.strip(),
                hashed_password=hashed_pwd,
                full_name=user_in.full_name,
                is_active=True,
                is_verified=False,
            )

            # Assign default role 'student'
            student_role = await self.uow.roles.get_by_name("student")
            if student_role:
                await self.uow.users.assign_role(user, student_role)
            else:
                logger.warning("default_role_student_not_found_creating_it")
                new_role = await self.uow.roles.create(
                    name="student",
                    description="Default CTF student role",
                )
                await self.uow.users.assign_role(user, new_role)

            # Log audit event
            await self.uow.audit_logs.log_action(
                action="user_registered",
                resource="user",
                user_id=user.id,
                ip_address=ip_address,
                details={"username": user.username, "email": user.email},
            )

            # Commit atomic transaction
            await self.uow.commit()

            # Reload with roles populated
            user_with_roles = await self.uow.users.get_with_roles(user.id)
            return user_with_roles or user

    async def authenticate(
        self,
        credentials: LoginRequest,
        ip_address: str | None = None,
    ) -> TokenResponse:
        """
        Authenticates user credentials and issues JWT access and refresh tokens.
        """
        identifier = credentials.username_or_email.strip()
        async with self.uow:
            # Check by email or username
            if "@" in identifier:
                user = await self.uow.users.get_by_email(identifier)
            else:
                user = await self.uow.users.get_by_username(identifier)

            if not user or not verify_password(credentials.password, user.hashed_password):
                # Log failed attempt for intrusion detection
                await self.uow.audit_logs.log_action(
                    action="login_failed",
                    resource="auth",
                    user_id=user.id if user else None,
                    status="failure",
                    ip_address=ip_address,
                    details={"identifier": identifier},
                )
                await self.uow.commit()
                raise AuthenticationError("Invalid username/email or password")

            if not user.is_active:
                raise AuthenticationError("This user account is inactive. Contact an administrator.")

            # Generate tokens with assigned role claims
            roles = user.role_names
            access_token = create_access_token(subject=user.id, roles=roles)
            refresh_token = create_refresh_token(subject=user.id)

            # Log successful login
            await self.uow.audit_logs.log_action(
                action="login_successful",
                resource="auth",
                user_id=user.id,
                status="success",
                ip_address=ip_address,
            )
            await self.uow.commit()

            return TokenResponse(
                access_token=access_token,
                refresh_token=refresh_token,
                token_type="bearer",  # noqa: S106
                expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            )

    async def refresh_access_token(
        self,
        refresh_token: str,
        ip_address: str | None = None,
    ) -> TokenResponse:
        """
        Validates refresh token and generates a fresh pair of tokens.
        """
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise AuthenticationError("Invalid token type. Expected refresh token.")

        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Malformed token: missing subject.")

        async with self.uow:
            user = await self.uow.users.get_with_roles(int(user_id))
            if not user or not user.is_active:
                raise AuthenticationError("User is no longer active or does not exist.")

            new_access_token = create_access_token(subject=user.id, roles=user.role_names)
            new_refresh_token = create_refresh_token(subject=user.id)

            await self.uow.audit_logs.log_action(
                action="token_refreshed",
                resource="auth",
                user_id=user.id,
                ip_address=ip_address,
            )
            await self.uow.commit()

            return TokenResponse(
                access_token=new_access_token,
                refresh_token=new_refresh_token,
                token_type="bearer",  # noqa: S106
                expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            )

    async def logout(
        self,
        user_id: int,
        ip_address: str | None = None,
    ) -> LogoutResponse:
        """
        Records logout audit event.
        """
        async with self.uow:
            await self.uow.audit_logs.log_action(
                action="logout",
                resource="auth",
                user_id=user_id,
                ip_address=ip_address,
            )
            await self.uow.commit()

        return LogoutResponse(message="Successfully logged out.")
