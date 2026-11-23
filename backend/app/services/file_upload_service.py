"""
============================================
File Upload Service
============================================
Coordinates file ingestion:
1. Validates files (size, extension, MIME, malware check)
2. Generates cryptographic hashes (SHA-256, MD5)
3. Detects duplicate uploads in the challenge
4. Stores files into workspace/uploads/
5. If archive, safely extracts into workspace/analysis/extracted/
6. Updates database records atomically
============================================
"""

from pathlib import Path

from fastapi import UploadFile

from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.database.models.challenge_file import ChallengeFile
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.schemas.challenge_file import ChallengeFileResponse, FileUploadSummary
from app.services.archive_service import ArchiveService
from app.services.hash_service import HashService
from app.services.validation_service import ValidationService
from app.services.workspace_service import WorkspaceService
from app.storage.base import AbstractStorageProvider
from app.utils.filename_sanitizer import sanitize_filename

logger = get_logger(__name__)


class FileUploadService:
    """Service orchestrating file uploads, validation, storage, and archive unpacking."""

    def __init__(
        self,
        uow: AbstractUnitOfWork,
        storage: AbstractStorageProvider,
    ):
        self.uow = uow
        self.storage = storage
        self.validator = ValidationService()
        self.archive_service = ArchiveService()
        self.workspace_service = WorkspaceService(uow)

    async def upload_files(
        self,
        challenge_id: int,
        files: list[UploadFile],
        user_id: int | None = None,
        ip_address: str | None = None,
    ) -> FileUploadSummary:
        """
        Processes batch file uploads for a challenge.
        """
        async with self.uow:
            challenge = await self.uow.challenges.get_with_relations(challenge_id)
            if not challenge:
                raise NotFoundError("Challenge", challenge_id=challenge_id)

        # Ensure physical workspace exists
        await self.workspace_service.create_workspace(challenge_id)
        workspace_dir = self.workspace_service.get_workspace_dir(challenge_id)
        uploads_dir = workspace_dir / "uploads"
        analysis_dir = workspace_dir / "analysis" / "extracted"

        uploaded_records: list[ChallengeFile] = []
        extracted_archive_count = 0
        total_bytes = 0

        for file_item in files:
            raw_filename = file_item.filename or "uploaded_file.bin"
            clean_name = sanitize_filename(raw_filename)

            # Read content into memory
            content = await file_item.read()
            total_bytes += len(content)

            # 1. Validation & MIME detection
            mime_type = self.validator.validate_file(clean_name, content)

            # 2. Hashing
            sha256, md5, file_size = HashService.generate_hashes(content)

            async with self.uow:
                # 3. Duplicate detection
                await HashService.assert_not_duplicate(self.uow, challenge_id, sha256, clean_name)

                # 4. Save file to workspace/uploads/
                target_file_path = uploads_dir / clean_name
                # Avoid clobbering existing file with same name by appending hash prefix if needed
                if target_file_path.exists():
                    target_file_path = uploads_dir / f"{sha256[:8]}_{clean_name}"

                await self.storage.save_file(str(target_file_path), content)

                # 5. Archive extraction if applicable
                is_arch = self.archive_service.is_archive(clean_name, mime_type)
                is_extracted = False
                extracted_path_str: str | None = None

                if is_arch:
                    try:
                        archive_extract_target = analysis_dir / Path(clean_name).stem
                        self.archive_service.extract(target_file_path, archive_extract_target)
                        is_extracted = True
                        extracted_path_str = str(archive_extract_target.relative_to(workspace_dir))
                        extracted_archive_count += 1
                    except Exception as exc:
                        logger.warning(
                            "archive_auto_extraction_deferred",
                            filename=clean_name,
                            error=str(exc),
                        )

                # 6. Database persistence
                file_record = await self.uow.challenge_files.create(
                    challenge_id=challenge_id,
                    filename=clean_name,
                    storage_path=str(target_file_path.relative_to(workspace_dir)),
                    file_size=file_size,
                    mime_type=mime_type,
                    sha256=sha256,
                    md5=md5,
                    is_archive=is_arch,
                    is_extracted=is_extracted,
                    extracted_path=extracted_path_str,
                    uploaded_by_id=user_id,
                )

                # Audit log
                await self.uow.audit_logs.log_action(
                    action="challenge_file_uploaded",
                    resource="challenge_file",
                    user_id=user_id,
                    ip_address=ip_address,
                    details={
                        "challenge_id": challenge_id,
                        "filename": clean_name,
                        "sha256": sha256,
                        "is_archive": is_arch,
                    },
                )
                await self.uow.commit()
                uploaded_records.append(file_record)

        file_responses = [
            ChallengeFileResponse(
                id=rec.id,
                challenge_id=rec.challenge_id,
                filename=rec.filename,
                file_size=rec.file_size,
                mime_type=rec.mime_type,
                sha256=rec.sha256,
                md5=rec.md5,
                is_archive=rec.is_archive,
                is_extracted=rec.is_extracted,
                extracted_path=rec.extracted_path,
                created_at=rec.created_at,
            )
            for rec in uploaded_records
        ]

        return FileUploadSummary(
            uploaded_files=file_responses,
            extracted_archives=extracted_archive_count,
            total_bytes_uploaded=total_bytes,
        )
