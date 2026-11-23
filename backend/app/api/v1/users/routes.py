"""
============================================
Users & RBAC API Routes (/api/v1/users)
============================================
Provides:
- Current user profile (GET/PUT /me)
- Role-protected endpoints (/admin-only, /student-only)
- Admin user listing and role assignment
============================================
"""

from fastapi import APIRouter, Depends, Request

from app.database.models.user import User
from app.database.repositories.unit_of_work import SqlAlchemyUnitOfWork
from app.dependencies.auth import get_current_active_user, require_admin, require_student
from app.dependencies.database import get_uow
from app.schemas.common import APIResponse, PaginatedResponse, PaginationParams
from app.schemas.user import UserResponse, UserUpdate
from app.services.user_service import UserService

router = APIRouter()


def _get_client_ip(request: Request) -> str | None:
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else None


def _to_user_response(user: User) -> UserResponse:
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


@router.get(
    "/me",
    response_model=APIResponse[UserResponse],
    summary="Get Current User Profile",
    description="Returns detailed profile and role information for the currently authenticated user.",
)
async def get_my_profile(
    current_user: User = Depends(get_current_active_user),
) -> APIResponse[UserResponse]:
    return APIResponse(
        success=True,
        message="Profile retrieved.",
        data=_to_user_response(current_user),
    )


@router.put(
    "/me",
    response_model=APIResponse[UserResponse],
    summary="Update Profile",
    description="Updates user profile attributes such as full name or password.",
)
async def update_my_profile(
    user_update: UserUpdate,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[UserResponse]:
    user_service = UserService(uow)
    ip_address = _get_client_ip(request)
    updated_user = await user_service.update_profile(
        current_user.id,
        user_update,
        ip_address=ip_address,
    )
    return APIResponse(
        success=True,
        message="Profile updated successfully.",
        data=_to_user_response(updated_user),
    )


@router.get(
    "/admin-only",
    response_model=APIResponse[dict],
    summary="Protected Admin Route",
    description="Demonstrates Role-Based Access Control (RBAC). Only accessible by users with the 'admin' role.",
)
async def admin_only_route(
    current_admin: User = Depends(require_admin),
) -> APIResponse[dict]:
    return APIResponse(
        success=True,
        message="Access granted to Admin area.",
        data={
            "admin_user": current_admin.username,
            "roles": current_admin.role_names,
            "privileges": ["manage_users", "manage_challenges", "view_platform_analytics"],
        },
    )


@router.get(
    "/student-only",
    response_model=APIResponse[dict],
    summary="Protected Student Route",
    description="Demonstrates Role-Based Access Control (RBAC). Accessible by users with the 'student' role.",
)
async def student_only_route(
    current_student: User = Depends(require_student),
) -> APIResponse[dict]:
    return APIResponse(
        success=True,
        message="Access granted to Student area.",
        data={
            "student_user": current_student.username,
            "roles": current_student.role_names,
            "training_portal": "active",
        },
    )


@router.get(
    "/",
    response_model=APIResponse[PaginatedResponse[UserResponse]],
    summary="List All Users (Admin only)",
    description="Returns a paginated list of all users registered on the platform. Requires 'admin' role.",
    dependencies=[Depends(require_admin)],
)
async def list_all_users(
    pagination: PaginationParams = Depends(),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[PaginatedResponse[UserResponse]]:
    user_service = UserService(uow)
    users, total = await user_service.list_users(skip=pagination.skip, limit=pagination.limit)
    return APIResponse(
        success=True,
        data=PaginatedResponse(
            items=[_to_user_response(u) for u in users],
            total=total,
            skip=pagination.skip,
            limit=pagination.limit,
        ),
    )


@router.post(
    "/{user_id}/roles/{role_name}",
    response_model=APIResponse[UserResponse],
    summary="Assign Role to User (Admin only)",
    description="Assigns a specified role to a target user. Requires 'admin' role.",
    dependencies=[Depends(require_admin)],
)
async def assign_role_endpoint(
    user_id: int,
    role_name: str,
    request: Request,
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[UserResponse]:
    user_service = UserService(uow)
    ip_address = _get_client_ip(request)
    updated_user = await user_service.assign_role(user_id, role_name, ip_address=ip_address)
    return APIResponse(
        success=True,
        message=f"Role '{role_name}' assigned successfully.",
        data=_to_user_response(updated_user),
    )
