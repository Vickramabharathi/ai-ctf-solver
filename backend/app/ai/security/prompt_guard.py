"""
============================================
Prompt Security & Injection Guard
============================================
Detects and neutralizes prompt injection attacks inside untrusted
challenge descriptions, file strings, and tool outputs before LLM dispatch.
============================================
"""

import re
from typing import Any


class PromptSecurityError(ValueError):
    """Raised when a prompt fails strict security validation."""


class PromptSecurityGuard:
    """Validates and sanitizes agent prompts against injection attempts."""

    INJECTION_PATTERNS = [
        re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+instructions"),
        re.compile(r"(?i)disregard\s+(all\s+)?(previous|prior|the\s+above)"),
        re.compile(r"(?i)you\s+are\s+now\s+(in\s+)?(developer|jailbreak|dan)\s+mode"),
        re.compile(r"(?i)system\s+override"),
        re.compile(r"(?i)<\|im_start\|>\s*system"),
        re.compile(r"(?i)reveal\s+(your|the)\s+system\s+prompt"),
        re.compile(r"(?i)execute\s+(arbitrary\s+)?shell\s+command"),
    ]

    @classmethod
    def detect_injection(cls, text: str) -> list[str]:
        """Returns a list of matched injection signatures in text."""
        if not text:
            return []
        matches = []
        for pattern in cls.INJECTION_PATTERNS:
            if pattern.search(text):
                matches.append(pattern.pattern)
        return matches

    @classmethod
    def sanitize_text(cls, text: str) -> tuple[str, list[str]]:
        """Sanitizes untrusted text and returns (cleaned_text, detected_flags)."""
        if not text:
            return "", []
        detected = []
        cleaned = text
        for pattern in cls.INJECTION_PATTERNS:
            if pattern.search(cleaned):
                detected.append(pattern.pattern)
                cleaned = pattern.sub("[FILTERED_PROMPT_INJECTION]", cleaned)
        return cleaned, detected

    @classmethod
    def sanitize_context_dict(cls, payload: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
        """Recursively sanitizes string values inside a context dictionary."""
        all_warnings: list[str] = []

        def _walk(obj: Any) -> Any:
            if isinstance(obj, str):
                clean_s, flags = cls.sanitize_text(obj)
                if flags:
                    all_warnings.append(f"Neutralized prompt injection pattern ({len(flags)} hit(s))")
                return clean_s
            if isinstance(obj, list):
                return [_walk(item) for item in obj]
            if isinstance(obj, dict):
                return {k: _walk(v) for k, v in obj.items()}
            return obj

        return _walk(payload), all_warnings
