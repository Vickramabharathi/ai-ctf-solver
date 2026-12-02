"""
============================================
Security Command Validator
============================================
Strict gatekeeper validating requested tools, parameters, and paths.
Prevents command injection, directory traversal, shell escapes,
and interactive/reverse shells.
============================================
"""

import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)


class SecurityValidationError(ValueError):
    """Raised when an execution request violates security policies."""


class SecurityValidator:
    """Validates and sanitizes structured tool execution requests."""

    # Prohibited shell metacharacters and operators
    FORBIDDEN_SHELL_PATTERNS = [
        re.compile(r"[;&|`$><]"),  # Chaining, pipes, backticks, redirection, variable expansions
        re.compile(r"\$\(.*\)"),  # Command substitution $(cmd)
        re.compile(r"`.*`"),  # Backtick command substitution
        re.compile(r"\\x[0-9a-fA-F]{2}"),  # Hex escape sequences
        re.compile(r"(?i)\b(bash|sh|zsh|dash|ksh|csh|tcsh)\b\s+-i"),  # Interactive shell
        re.compile(r"(?i)/dev/(tcp|udp)"),  # Bash network redirection
        re.compile(r"(?i)\b(nc|ncat|netcat)\b.*(-e|-c)"),  # Netcat reverse shell
        re.compile(r"(?i)\b(rm\s+-rf|mkfs|dd\s+if=|sudo|su|chmod\s+777)\b"),  # Destructive/priv commands
    ]

    # Flags that trigger interactive prompts or unauthorized file writes outside sandbox
    FORBIDDEN_ARGUMENT_PATTERNS = [
        re.compile(r"^-[a-zA-Z]*i[a-zA-Z]*$"),  # Short interactive flags (e.g. -i, -it)
        re.compile(r"^--interactive$"),
        re.compile(r"^--shell$"),
        re.compile(r"^--eval$"),
    ]

    @classmethod
    def validate_tool_name(cls, tool_name: str, allowed_tools: set[str]) -> str:
        """Ensures tool name is in the authorized registry whitelist."""
        cleaned = tool_name.strip().lower()
        if not re.match(r"^[a-z0-9_-]+$", cleaned):
            raise SecurityValidationError(f"Invalid tool name format: '{tool_name}'")
        if cleaned not in allowed_tools:
            raise SecurityValidationError(
                f"Tool '{cleaned}' is not authorized. Must be one of registered tools: {sorted(allowed_tools)}"
            )
        return cleaned

    @classmethod
    def validate_arguments(cls, args: list[str]) -> list[str]:
        """Sanitizes each argument against shell metacharacters and forbidden flags."""
        sanitized_args: list[str] = []
        for arg in args:
            raw_arg = str(arg).strip()
            if not raw_arg:
                continue

            # Check for shell metacharacters
            for pattern in cls.FORBIDDEN_SHELL_PATTERNS:
                if pattern.search(raw_arg):
                    raise SecurityValidationError(
                        f"Security policy violation: Argument '{raw_arg}' "
                        f"contains prohibited pattern: {pattern.pattern}"
                    )

            # Check for forbidden interactive flags
            for pattern in cls.FORBIDDEN_ARGUMENT_PATTERNS:
                if pattern.match(raw_arg):
                    raise SecurityValidationError(
                        f"Security policy violation: Interactive flag '{raw_arg}' is prohibited."
                    )

            sanitized_args.append(raw_arg)
        return sanitized_args

    @classmethod
    def validate_workspace_path(cls, workspace_root: Path, target_relative_path: str) -> Path:
        """
        Validates that a targeted file or directory resides strictly inside the workspace.
        Prevents Zip Slip and Path Traversal attacks (e.g. ../../../etc/passwd).
        """
        if not target_relative_path:
            raise SecurityValidationError("Target path cannot be empty")

        raw_target = target_relative_path.strip()
        if raw_target.startswith(("/", "\\")) or Path(raw_target).is_absolute():
            raise SecurityValidationError(
                f"Absolute paths are prohibited: '{target_relative_path}' must be relative to workspace"
            )

        candidate = (workspace_root / raw_target).resolve()
        workspace_resolved = workspace_root.resolve()

        try:
            candidate.relative_to(workspace_resolved)
        except ValueError as err:
            raise SecurityValidationError(
                f"Directory traversal detected: '{target_relative_path}' escapes workspace '{workspace_root}'"
            ) from err

        return candidate
