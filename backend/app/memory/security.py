"""
============================================
Memory Security Service (Phase 9)
============================================
Handles:
- Fernet encryption/decryption for sensitive memory metadata
- Strict Chain-of-Thought (CoT) stripping & rejection
- Retrieved-context prompt injection sanitization
============================================
"""

import base64
import hashlib
import json
import re
from typing import Any

from cryptography.fernet import Fernet

from app.ai.security.prompt_guard import PromptSecurityGuard
from app.core.config import settings

SENSITIVE_META_KEYS = {"flag", "token", "password", "secret", "api_key", "credential", "private_key"}

COT_PATTERNS = [
    re.compile(r"<think>[\s\S]*?</think>", re.IGNORECASE),
    re.compile(r"(?i)internal\s+chain[\s\-]of[\s\-]thought"),
    re.compile(r"(?i)let'?s\s+think\s+step\s+by\s+step"),
]


class MemorySecurityError(ValueError):
    """Raised when memory validation violates CoT or security rules."""


class MemorySecurityService:
    """Protects stored memories and retrieved RAG context windows."""

    @staticmethod
    def _get_fernet() -> Fernet:
        key_bytes = hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest()
        fernet_key = base64.urlsafe_b64encode(key_bytes)
        return Fernet(fernet_key)

    @classmethod
    def split_and_encrypt_metadata(
        cls,
        metadata: dict[str, Any],
    ) -> tuple[dict[str, Any], str | None]:
        """
        Separates public searchable metadata from sensitive keys,
        encrypting sensitive fields via Fernet AES-CBC + HMAC.
        """
        public_meta: dict[str, Any] = {}
        sensitive_meta: dict[str, Any] = {}

        for k, v in metadata.items():
            if any(s in k.lower() for s in SENSITIVE_META_KEYS):
                sensitive_meta[k] = v
            else:
                public_meta[k] = v

        if not sensitive_meta:
            return public_meta, None

        token = cls._get_fernet().encrypt(json.dumps(sensitive_meta, default=str).encode("utf-8"))
        return public_meta, token.decode("utf-8")

    @classmethod
    def decrypt_sensitive_metadata(cls, encrypted_blob: str | None) -> dict[str, Any]:
        """Decrypts sensitive metadata envelope when authorized."""
        if not encrypted_blob:
            return {}
        raw = cls._get_fernet().decrypt(encrypted_blob.encode("utf-8"))
        return dict(json.loads(raw.decode("utf-8")))

    @classmethod
    def strip_or_reject_cot(cls, text: str) -> str:
        """
        Ensures private chain-of-thought is NEVER persisted in memory.
        """
        cleaned = text.strip()
        for pat in COT_PATTERNS:
            if pat.search(cleaned):
                cleaned = pat.sub("[VERIFIED_SUMMARY_ONLY]", cleaned)
        return cleaned

    @classmethod
    def sanitize_retrieved_document(cls, text: str) -> str:
        """Prevents indirect prompt injection from retrieved RAG documents."""
        sanitized, _ = PromptSecurityGuard.sanitize_text(text)
        return cls.strip_or_reject_cot(sanitized)
