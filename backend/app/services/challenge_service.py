"""
============================================
Challenge Service
============================================
Encapsulates Challenge business workflows:
- CRUD for Challenge entities
- Automatic Workspace provisioning upon challenge creation
- Deleting physical workspaces upon challenge deletion
- Querying and filtering challenges
============================================
"""

from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.database.models.challenge import Challenge
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.schemas.challenge import ChallengeCreate, ChallengeUpdate
from app.services.workspace_service import WorkspaceService

logger = get_logger(__name__)


class ChallengeService:
    """Service managing challenge entities and orchestrating workspace creation."""

    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow
        self.workspace_service = WorkspaceService(uow)

    async def create_challenge(
        self,
        challenge_in: ChallengeCreate,
        user_id: int | None = None,
        ip_address: str | None = None,
    ) -> Challenge:
        """
        Creates a new challenge and provisions an isolated workspace on disk.
        """
        async with self.uow:
            challenge = await self.uow.challenges.create(
                title=challenge_in.title.strip(),
                description=challenge_in.description,
                difficulty=challenge_in.difficulty.lower().strip(),
                expected_category=challenge_in.expected_category.lower().strip(),
                author=challenge_in.author,
                source_platform=challenge_in.source_platform,
                tags=challenge_in.tags,
                points=challenge_in.points,
                created_by_id=user_id,
            )

            await self.uow.audit_logs.log_action(
                action="challenge_created",
                resource="challenge",
                user_id=user_id,
                ip_address=ip_address,
                details={"challenge_id": challenge.id, "title": challenge.title},
            )
            await self.uow.commit()

        # Automatically provision physical workspace on disk
        await self.workspace_service.create_workspace(challenge.id)

        # Reload with relations
        async with self.uow:
            return await self.uow.challenges.get_with_relations(challenge.id) or challenge

    async def get_challenge(self, challenge_id: int) -> Challenge:
        """Fetches challenge details by ID with files and workspace."""
        async with self.uow:
            challenge = await self.uow.challenges.get_with_relations(challenge_id)
            if not challenge:
                raise NotFoundError("Challenge", challenge_id=challenge_id)
            return challenge

    async def list_challenges(
        self,
        skip: int = 0,
        limit: int = 50,
        category: str | None = None,
        difficulty: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Challenge], int]:
        """Lists challenges with optional filtering and search."""
        async with self.uow:
            return await self.uow.challenges.list_challenges(
                skip=skip,
                limit=limit,
                category=category,
                difficulty=difficulty,
                search=search,
            )

    async def update_challenge(
        self,
        challenge_id: int,
        update_in: ChallengeUpdate,
        user_id: int | None = None,
        ip_address: str | None = None,
    ) -> Challenge:
        """Updates challenge metadata."""
        async with self.uow:
            challenge = await self.uow.challenges.get_by_id(challenge_id)
            if not challenge:
                raise NotFoundError("Challenge", challenge_id=challenge_id)

            updates = update_in.model_dump(exclude_unset=True)
            if updates:
                await self.uow.challenges.update(challenge, **updates)
                await self.uow.audit_logs.log_action(
                    action="challenge_updated",
                    resource="challenge",
                    user_id=user_id,
                    ip_address=ip_address,
                    details={"challenge_id": challenge_id, "updated_fields": list(updates.keys())},
                )
                await self.uow.commit()

            return await self.uow.challenges.get_with_relations(challenge_id) or challenge

    async def delete_challenge(
        self,
        challenge_id: int,
        user_id: int | None = None,
        ip_address: str | None = None,
    ) -> bool:
        """Deletes challenge from database and removes its workspace folder."""
        async with self.uow:
            challenge = await self.uow.challenges.get_by_id(challenge_id)
            if not challenge:
                raise NotFoundError("Challenge", challenge_id=challenge_id)

            await self.uow.challenges.delete(challenge)
            await self.uow.audit_logs.log_action(
                action="challenge_deleted",
                resource="challenge",
                user_id=user_id,
                ip_address=ip_address,
                details={"challenge_id": challenge_id, "title": challenge.title},
            )
            await self.uow.commit()

        # Delete physical workspace from disk
        await self.workspace_service.delete_workspace(challenge_id)
        return True

    async def delete_challenge_file(
        self,
        challenge_id: int,
        file_id: int,
        user_id: int | None = None,
        ip_address: str | None = None,
    ) -> bool:
        """Deletes an uploaded file from disk and database."""
        async with self.uow:
            file_record = await self.uow.challenge_files.get_by_id(file_id)
            if not file_record or file_record.challenge_id != challenge_id:
                raise NotFoundError("ChallengeFile", file_id=file_id, challenge_id=challenge_id)

            workspace_dir = self.workspace_service.get_workspace_dir(challenge_id)
            actual_path = workspace_dir / file_record.storage_path
            if actual_path.exists():
                actual_path.unlink()

            await self.uow.challenge_files.delete(file_record)
            await self.uow.audit_logs.log_action(
                action="challenge_file_deleted",
                resource="challenge_file",
                user_id=user_id,
                ip_address=ip_address,
                details={"challenge_id": challenge_id, "file_id": file_id},
            )
            await self.uow.commit()
            return True
