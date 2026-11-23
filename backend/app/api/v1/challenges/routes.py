"""
============================================
Challenge & Workspace API Routes (/api/v1/challenges)
============================================
Endpoints for:
- Challenge CRUD operations
- Secure multi-file upload with metadata extraction
- Archive extraction and Zip Slip prevention
- Workspace folder inspection and reset
============================================
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query, Request, UploadFile, status

from app.database.models.challenge import Challenge
from app.database.models.challenge_file import ChallengeFile
from app.database.models.user import User
from app.database.models.workspace import Workspace
from app.database.repositories.unit_of_work import SqlAlchemyUnitOfWork
from app.dependencies.auth import get_current_active_user
from app.dependencies.database import get_uow
from app.schemas.challenge import (
    ChallengeCreate,
    ChallengeDetailResponse,
    ChallengeResponse,
    ChallengeUpdate,
)
from app.schemas.challenge_file import ChallengeFileResponse, FileUploadSummary
from app.schemas.common import APIResponse, PaginatedResponse, PaginationParams
from app.schemas.workspace import (
    WorkspaceFileListResponse,
    WorkspaceResetResponse,
    WorkspaceResponse,
)
from app.services.challenge_service import ChallengeService
from app.services.file_upload_service import FileUploadService
from app.services.workspace_service import WorkspaceService
from app.storage.base import AbstractStorageProvider
from app.storage.local import LocalStorageProvider

router = APIRouter()


def _get_client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def _get_storage() -> AbstractStorageProvider:
    return LocalStorageProvider()


def _to_challenge_response(c: Challenge) -> ChallengeResponse:
    return ChallengeResponse(
        id=c.id,
        title=c.title,
        description=c.description,
        difficulty=c.difficulty,
        expected_category=c.expected_category,
        author=c.author,
        source_platform=c.source_platform,
        tags=c.tags or [],
        points=c.points,
        created_by_id=c.created_by_id,
        created_at=c.created_at,
        files_count=len(c.files) if hasattr(c, "files") and c.files is not None else 0,
        has_workspace=c.workspace is not None if hasattr(c, "workspace") else False,
    )


def _to_file_response(f: ChallengeFile) -> ChallengeFileResponse:
    return ChallengeFileResponse(
        id=f.id,
        challenge_id=f.challenge_id,
        filename=f.filename,
        file_size=f.file_size,
        mime_type=f.mime_type,
        sha256=f.sha256,
        md5=f.md5,
        is_archive=f.is_archive,
        is_extracted=f.is_extracted,
        extracted_path=f.extracted_path,
        created_at=f.created_at,
    )


def _to_workspace_response(w: Workspace | None) -> WorkspaceResponse | None:
    if not w:
        return None
    return WorkspaceResponse(
        id=w.id,
        challenge_id=w.challenge_id,
        workspace_dir=w.workspace_dir,
        status=w.status,
        total_size_bytes=w.total_size_bytes,
        created_at=w.created_at,
    )


# ============================================
# Challenge CRUD Endpoints
# ============================================


@router.post(
    "",
    response_model=APIResponse[ChallengeResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create Challenge",
    description="Registers a new challenge and automatically provisions an isolated workspace on disk.",
)
async def create_challenge(
    challenge_in: ChallengeCreate,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[ChallengeResponse]:
    service = ChallengeService(uow)
    ip_address = _get_client_ip(request)
    created = await service.create_challenge(
        challenge_in=challenge_in,
        user_id=current_user.id,
        ip_address=ip_address,
    )
    return APIResponse(
        success=True,
        message="Challenge created and workspace provisioned.",
        data=_to_challenge_response(created),
    )


@router.get(
    "",
    response_model=APIResponse[PaginatedResponse[ChallengeResponse]],
    summary="List Challenges",
    description=(
        "Returns a paginated list of challenges with optional filters for category, "
        "difficulty, or search term."
    ),
)
async def list_challenges(
    category: str | None = Query(None, description="Filter by category (web, crypto, forensics, reverse, pwn, osint)"),
    difficulty: str | None = Query(None, description="Filter by difficulty (easy, medium, hard, insane)"),
    search: str | None = Query(None, description="Search term matching title or description"),
    pagination: PaginationParams = Depends(),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[PaginatedResponse[ChallengeResponse]]:
    service = ChallengeService(uow)
    challenges, total = await service.list_challenges(
        skip=pagination.skip,
        limit=pagination.limit,
        category=category,
        difficulty=difficulty,
        search=search,
    )
    return APIResponse(
        success=True,
        data=PaginatedResponse(
            items=[_to_challenge_response(c) for c in challenges],
            total=total,
            skip=pagination.skip,
            limit=pagination.limit,
        ),
    )


@router.get(
    "/{challenge_id}",
    response_model=APIResponse[ChallengeDetailResponse],
    summary="Get Challenge Details",
    description="Retrieves challenge details, associated uploaded files, and workspace configuration.",
)
async def get_challenge(
    challenge_id: int,
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[ChallengeDetailResponse]:
    service = ChallengeService(uow)
    challenge = await service.get_challenge(challenge_id)
    return APIResponse(
        success=True,
        data=ChallengeDetailResponse(
            id=challenge.id,
            title=challenge.title,
            description=challenge.description,
            difficulty=challenge.difficulty,
            expected_category=challenge.expected_category,
            author=challenge.author,
            source_platform=challenge.source_platform,
            tags=challenge.tags or [],
            points=challenge.points,
            created_by_id=challenge.created_by_id,
            created_at=challenge.created_at,
            files=[_to_file_response(f) for f in challenge.files],
            workspace=_to_workspace_response(challenge.workspace),
        ),
    )


@router.put(
    "/{challenge_id}",
    response_model=APIResponse[ChallengeResponse],
    summary="Update Challenge",
    description="Updates challenge metadata (title, difficulty, points, tags).",
)
async def update_challenge(
    challenge_id: int,
    update_data: ChallengeUpdate,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[ChallengeResponse]:
    service = ChallengeService(uow)
    ip_address = _get_client_ip(request)
    updated = await service.update_challenge(
        challenge_id=challenge_id,
        update_in=update_data,
        user_id=current_user.id,
        ip_address=ip_address,
    )
    return APIResponse(
        success=True,
        message="Challenge updated successfully.",
        data=_to_challenge_response(updated),
    )


@router.delete(
    "/{challenge_id}",
    response_model=APIResponse[dict],
    summary="Delete Challenge",
    description="Deletes a challenge and completely removes its physical workspace from disk.",
)
async def delete_challenge(
    challenge_id: int,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[dict]:
    service = ChallengeService(uow)
    ip_address = _get_client_ip(request)
    await service.delete_challenge(
        challenge_id=challenge_id,
        user_id=current_user.id,
        ip_address=ip_address,
    )
    return APIResponse(
        success=True,
        message=f"Challenge {challenge_id} and its workspace have been deleted.",
        data={"challenge_id": challenge_id},
    )


# ============================================
# File Upload & Workspace Endpoints
# ============================================


@router.post(
    "/{challenge_id}/upload",
    response_model=APIResponse[FileUploadSummary],
    summary="Upload Challenge Files",
    description=(
        "Uploads one or more challenge assets (ZIP, RAR, 7z, tar, gz, ELF, PE, PCAP, images, documents). "
        "Validates file size, extensions, MIME types, generates SHA-256/MD5 hashes, and extracts archives "
        "with Zip Slip protections."
    ),
)
async def upload_challenge_files(
    challenge_id: int,
    files: list[UploadFile],
    request: Request,
    current_user: User = Depends(get_current_active_user),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    storage: AbstractStorageProvider = Depends(_get_storage),
) -> APIResponse[FileUploadSummary]:
    upload_service = FileUploadService(uow, storage)
    ip_address = _get_client_ip(request)
    summary = await upload_service.upload_files(
        challenge_id=challenge_id,
        files=files,
        user_id=current_user.id,
        ip_address=ip_address,
    )
    return APIResponse(
        success=True,
        message=f"Uploaded {len(summary.uploaded_files)} file(s) successfully.",
        data=summary,
    )


@router.get(
    "/{challenge_id}/files",
    response_model=APIResponse[WorkspaceFileListResponse],
    summary="List Challenge Files & Workspace Tree",
    description="Inspects the challenge workspace and returns a categorized file tree (uploads, analysis, artifacts).",
)
async def list_challenge_files(
    challenge_id: int,
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[WorkspaceFileListResponse]:
    ws_service = WorkspaceService(uow)
    tree = await ws_service.list_workspace_files(challenge_id)
    return APIResponse(
        success=True,
        data=tree,
    )


@router.delete(
    "/{challenge_id}/files/{file_id}",
    response_model=APIResponse[dict],
    summary="Delete Uploaded File",
    description="Deletes an uploaded file from disk and removes its database record.",
)
async def delete_challenge_file(
    challenge_id: int,
    file_id: int,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[dict]:
    service = ChallengeService(uow)
    ip_address = _get_client_ip(request)
    await service.delete_challenge_file(
        challenge_id=challenge_id,
        file_id=file_id,
        user_id=current_user.id,
        ip_address=ip_address,
    )
    return APIResponse(
        success=True,
        message=f"File {file_id} deleted successfully.",
        data={"challenge_id": challenge_id, "file_id": file_id},
    )


@router.post(
    "/{challenge_id}/workspace/reset",
    response_model=APIResponse[WorkspaceResetResponse],
    summary="Reset Challenge Workspace",
    description="Clears analysis, output, logs, reports, and artifacts directories while preserving uploads.",
)
async def reset_workspace(
    challenge_id: int,
    current_user: User = Depends(get_current_active_user),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> APIResponse[WorkspaceResetResponse]:
    ws_service = WorkspaceService(uow)
    await ws_service.reset_workspace(challenge_id)
    return APIResponse(
        success=True,
        message="Workspace reset successfully.",
        data=WorkspaceResetResponse(
            challenge_id=challenge_id,
            reset_at=datetime.now(UTC),
        ),
    )
