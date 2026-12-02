"""
============================================
Base Tool Wrapper Contract
============================================
Defines the abstract interface for cybersecurity tool execution plugins,
argument filtering, output parsing, and structured normalization.
============================================
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseToolWrapper(ABC):
    """Abstract base class for all pluggable cybersecurity tools."""

    name: str
    category: str
    description: str
    risk_level: str = "LOW"  # LOW, MEDIUM, HIGH, CRITICAL
    default_timeout: int = 60
    allowed_args: list[str] = []
    forbidden_args: list[str] = []
    docker_image: str = "ctf-tool-sandbox:latest"
    network_enabled: bool = False

    @abstractmethod
    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        """Constructs the sanitized CLI command array."""
        raise NotImplementedError

    @abstractmethod
    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        """Extracts structured intelligence from stdout/stderr."""
        raise NotImplementedError

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        """Provides analytical tips and next-step actions based on results."""
        return []

    def normalize_result(
        self,
        exit_code: int,
        stdout: str,
        stderr: str,
        duration_ms: int,
        version: str = "1.0.0",
    ) -> dict[str, Any]:
        """Produces the unified tool execution result JSON schema."""
        parsed = self.parse_output(exit_code, stdout, stderr)
        recommendations = self.get_recommendations(parsed)
        status = "SUCCESS" if exit_code == 0 else "FAILED"

        return {
            "tool": self.name,
            "version": version,
            "status": status,
            "execution_time_ms": duration_ms,
            "exit_code": exit_code,
            "stdout": stdout,
            "stderr": stderr,
            "parsed_results": parsed,
            "recommendations": recommendations,
        }
