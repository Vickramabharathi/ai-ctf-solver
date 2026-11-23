"""
============================================
Cryptographic Hash Utilities
============================================
Computes SHA-256 and MD5 digests for uploaded files and streams.
Used for integrity checks, duplicate detection, and threat intelligence.
============================================
"""

import hashlib


def calculate_sha256(content: bytes) -> str:
    """Computes the SHA-256 hexadecimal hash string for the given bytes."""
    return hashlib.sha256(content).hexdigest()


def calculate_md5(content: bytes) -> str:
    """Computes the MD5 hexadecimal hash string for the given bytes."""
    return hashlib.md5(content, usedforsecurity=False).hexdigest()


def calculate_hashes(content: bytes) -> tuple[str, str, int]:
    """
    Computes both SHA256 and MD5 hashes in one pass.
    Returns:
        tuple[str, str, int]: (sha256, md5, size_in_bytes)
    """
    sha = hashlib.sha256(content).hexdigest()
    md5 = hashlib.md5(content, usedforsecurity=False).hexdigest()
    return sha, md5, len(content)
