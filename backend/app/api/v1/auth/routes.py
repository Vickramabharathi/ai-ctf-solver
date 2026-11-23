"""
============================================
Authentication API Routes (/api/v1/auth)
============================================
Endpoints for user registration, login, token refresh, and logout.
No business logic resides in these route handlers; all logic
is delegated to AuthService via dependency injection.
============================================
"""

from fastapi import APIRouter, Depends, Request, status

from app.database.models.user import User
from app.database.repositories.unit_of_work import SqlAlchemyUnitOfWork
from app.dependencies.auth import get_current_user
from app.dependencies.database import get_uow
from app.schemas.auth import LoginRequest, LogoutResponse, RefreshTokenRequest, TokenResponse
from app.schemas.common import APIResponse
from app.schemas.user import UserCreate, UserResponse
from app.services.auth_service import AuthService

router = APIRouter()


def _get_client_ip(request: Request) -> str | None:
    """Extracts client IP address from request headers or socket."""
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else None


def _to_user_response(user: User) -> UserResponse:
    """Maps User ORM instance to UserResponse schema."""
    return UserResponse(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        is_active=user.is_active,
        is_verified=user.is_verified,
        created_at=user.created_at,
        roles=user.role_names,
    )


@router.post(
    "/register",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
    summary="User Registration",
    description=(
        "Registers a new user, hashes the password, assigns the default 'student' role, "
        "and logs an audit event."
    ),
)
async def register(
    user_in: UserCreate,
    request: Request,
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[UserResponse]:
    auth_service = AuthService(uow)
    ip_address = _get_client_ip(request)
    created_user = await auth_service.register(user_in, ip_address=ip_address)
    return APIResponse(
        success=True,
        message="User registered successfully with student role.",
        data=_to_user_response(created_user),
    )


@router.post(
    "/login",
    response_model=APIResponse[TokenResponse],
    summary="User Login",
    description="Verifies username/email and password, returns signed JWT access and refresh tokens.",
)
async def login(
    credentials: LoginRequest,
    request: Request,
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[TokenResponse]:
    auth_service = AuthService(uow)
    ip_address = _get_client_ip(request)
    token_response = await auth_service.authenticate(credentials, ip_address=ip_address)
    return APIResponse(
        success=True,
        message="Authentication successful.",
        data=token_response,
    )


@router.post(
    "/refresh",
    response_model=APIResponse[TokenResponse],
    summary="Refresh Access Token",
    description="Provides a new access token using a valid refresh token.",
)
async def refresh_token(
    payload: RefreshTokenRequest,
    request: Request,
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[TokenResponse]:
    auth_service = AuthService(uow)
    ip_address = _get_client_ip(request)
    token_response = await auth_service.refresh_access_token(
        payload.refresh_token,
        ip_address=ip_address,
    )
    return APIResponse(
        success=True,
        message="Access token refreshed successfully.",
        data=token_response,
    )


@router.post(
    "/logout",
    response_model=APIResponse[LogoutResponse],
    summary="User Logout",
    description="Logs out the current user and records an audit log.",
)
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[LogoutResponse]:
    auth_service = AuthService(uow)
    ip_address = _get_client_ip(request)
    logout_res = await auth_service.logout(current_user.id, ip_address=ip_address)
    return APIResponse(
        success=True,
        message="User logged out successfully.",
        data=logout_res,
    )
