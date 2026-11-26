"""
============================================
Hash Service
============================================
Computes file hashes and verifies uniqueness to prevent duplicate uploads.
============================================
"""

from typing import Any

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
    @classmethod
    def identify_hash(cls, hash_string: str) -> list[dict[str, Any]]:
        """
        Analyzes hash string length, character set, and format to identify
        candidate cryptographic hash algorithms, hashcat modes, and John the Ripper formats.
        """
        cleaned = hash_string.strip()
        length = len(cleaned)
        candidates: list[dict[str, Any]] = []

        is_hex = all(c in "0123456789abcdefABCDEF" for c in cleaned)

        # Bcrypt
        if cleaned.startswith(("$2a$", "$2b$", "$2y$")) and length == 60:
            candidates.append({"name": "bcrypt", "hashcat": 3200, "john": "bcrypt", "confidence": 99.0})

        # MD5 / NTLM / LM (32 hex characters)
        if is_hex and length == 32:
            candidates.extend([
                {"name": "MD5", "hashcat": 0, "john": "raw-md5", "confidence": 95.0},
                {"name": "NTLM", "hashcat": 1000, "john": "nt", "confidence": 85.0},
                {"name": "LM", "hashcat": 3000, "john": "lm", "confidence": 60.0},
            ])

        # SHA-1 / MySQL5 (40 hex characters)
        elif is_hex and length == 40:
            candidates.extend([
                {"name": "SHA-1", "hashcat": 100, "john": "raw-sha1", "confidence": 95.0},
                {"name": "MySQL5 / MySQL 4.1+", "hashcat": 300, "john": "mysql-sha1", "confidence": 80.0},
            ])

        # SHA-224 (56 hex characters)
        elif is_hex and length == 56:
            candidates.append({"name": "SHA-224", "hashcat": 1300, "john": "raw-sha224", "confidence": 95.0})

        # SHA-256 (64 hex characters)
        elif is_hex and length == 64:
            candidates.extend([
                {"name": "SHA-256", "hashcat": 1400, "john": "raw-sha256", "confidence": 95.0},
                {"name": "HMAC-SHA256", "hashcat": 1450, "john": "hmac-sha256", "confidence": 70.0},
            ])

        # SHA-384 (96 hex characters)
        elif is_hex and length == 96:
            candidates.append({"name": "SHA-384", "hashcat": 10800, "john": "raw-sha384", "confidence": 95.0})

        # SHA-512 (128 hex characters)
        elif is_hex and length == 128:
            candidates.extend([
                {"name": "SHA-512", "hashcat": 1700, "john": "raw-sha512", "confidence": 95.0},
                {"name": "Whirlpool", "hashcat": 6100, "john": "whirlpool", "confidence": 60.0},
            ])

        # Argon2
        elif cleaned.startswith("$argon2"):
            candidates.append({"name": "Argon2", "hashcat": 7300, "john": "argon2", "confidence": 99.0})

        return candidates
