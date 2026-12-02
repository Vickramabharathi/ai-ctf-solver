"""
============================================
Output Parser Service
============================================
Normalizes raw stdout/stderr from security tools into unified JSON payloads
with extracted findings and next-step recommendations.
============================================
"""

from typing import Any

from app.tools.base import BaseToolWrapper


class OutputParserService:
    """Service responsible for normalizing raw tool execution outputs."""

    @staticmethod
    def parse_and_normalize(
        wrapper: BaseToolWrapper,
        exit_code: int,
        stdout: str,
        stderr: str,
        duration_ms: int,
        version: str = "1.0.0",
    ) -> dict[str, Any]:
        """Executes wrapper-specific parsing and formats normalized JSON."""
        return wrapper.normalize_result(
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
            duration_ms=duration_ms,
            version=version,
        )
