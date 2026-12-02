"""
============================================
Tool Validation Service
============================================
Performs policy-driven validation on tool names, arguments (both global
and per-tool forbidden flags), and workspace-relative paths.
============================================
"""

from pathlib import Path

from app.sandbox.security_validator import SecurityValidationError, SecurityValidator
from app.tools.base import BaseToolWrapper


class ToolValidationService:
    """Validates execution plans against security policies and tool rules."""

    @staticmethod
    def validate_execution_request(
        tool_name: str,
        allowed_tools: set[str],
        wrapper: BaseToolWrapper,
        user_args: list[str],
        workspace_dir: Path,
        target_file: str | None = None,
    ) -> tuple[str, list[str], Path | None]:
        """Validates tool name, global/tool-specific arguments, and file paths."""
        clean_tool = SecurityValidator.validate_tool_name(tool_name, allowed_tools)
        clean_args = SecurityValidator.validate_arguments(user_args)

        # Enforce tool-specific forbidden flags
        forbidden_set = {f.lower() for f in wrapper.forbidden_args}
        for arg in clean_args:
            arg_lower = arg.lower()
            arg_key = arg_lower.split("=", 1)[0]
            if arg_lower in forbidden_set or arg_key in forbidden_set:
                raise SecurityValidationError(
                    f"Argument '{arg}' is explicitly forbidden for tool '{clean_tool}'."
                )

        validated_file = None
        if target_file:
            validated_file = SecurityValidator.validate_workspace_path(
                workspace_dir, target_file
            )

        return clean_tool, clean_args, validated_file
