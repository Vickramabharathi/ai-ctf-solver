"""
============================================
Sandbox Service
============================================
Coordinates container creation, workspace volume isolation,
timeout monitors, and telemetry collection.
============================================
"""

from pathlib import Path

from app.sandbox.docker_config import SandboxConfig
from app.sandbox.docker_driver import ContainerExecutionResult, DockerDriver
from app.sandbox.security_validator import SecurityValidator


class SandboxService:
    """Orchestrates containerized execution of validated commands."""

    def __init__(self, config: SandboxConfig | None = None):
        self.config = config or SandboxConfig()
        self.driver = DockerDriver(self.config)

    def validate_request(
        self,
        tool_name: str,
        allowed_tools: set[str],
        user_args: list[str],
        workspace_dir: Path,
        target_file: str | None = None,
    ) -> tuple[str, list[str], Path | None]:
        """
        Runs comprehensive security validations before launching containers.
        """
        clean_tool = SecurityValidator.validate_tool_name(tool_name, allowed_tools)
        clean_args = SecurityValidator.validate_arguments(user_args)
        validated_file = None
        if target_file:
            validated_file = SecurityValidator.validate_workspace_path(workspace_dir, target_file)

        return clean_tool, clean_args, validated_file

    async def execute_in_sandbox(
        self,
        command: list[str],
        workspace_dir: Path,
        timeout: int | None = None,
        network_enabled: bool = False,
        image: str | None = None,
    ) -> ContainerExecutionResult:
        """Runs the command in Docker sandbox and returns execution telemetry."""
        return await self.driver.run_in_sandbox(
            command=command,
            workspace_dir=workspace_dir,
            timeout=timeout,
            network_enabled=network_enabled,
            image=image,
        )
