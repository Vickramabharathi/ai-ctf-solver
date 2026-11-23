"""
============================================
Hash Service
============================================
Computes file hashes and verifies uniqueness to prevent duplicate uploads.
============================================
"""

from app.core.exceptions import ConflictError
from app.database.models.challenge_file import ChallengeFile
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.utils.hash_generator import calculate_hashes


class HashService:
    """Service handling cryptographic hashing and duplicate detection."""

    @staticmethod
    def generate_hashes(content: bytes) -> tuple[str, str, int]:
        """Returns (sha256, md5, size_bytes)."""
        return calculate_hashes(content)

    @staticmethod
    async def assert_not_duplicate(
        uow: AbstractUnitOfWork,
        challenge_id: int,
        sha256: str,
        filename: str,
    ) -> ChallengeFile | None:
        """
        Asserts that a file with the identical SHA256 has not already been uploaded.
        Raises ConflictError if duplicate.
        """
        existing = await uow.challenge_files.get_by_sha256(challenge_id, sha256)
        if existing:
            raise ConflictError(
                f"Duplicate upload detected: File '{filename}' has identical SHA-256 "
                f"hash to existing file '{existing.filename}'"
            )
        return None
