"""
============================================
Docker Service
============================================
Manages Docker sandbox availability checks, image configurations,
and container runtime isolation parameters.
============================================
"""

from pathlib import Path

from app.sandbox.docker_config import SandboxConfig
from app.sandbox.docker_driver import ContainerExecutionResult, DockerDriver


class DockerService:
    """Service encapsulating Docker daemon interaction and container execution."""

    def __init__(self, config: SandboxConfig | None = None):
        self.config = config or SandboxConfig()
        self.driver = DockerDriver(self.config)

    def is_available(self) -> bool:
        """Checks if the Docker daemon is reachable and enabled."""
        return self.driver.is_docker_available()

    async def execute_container(
        self,
        command: list[str],
        workspace_dir: Path,
        timeout: int | None = None,
        network_enabled: bool = False,
        image: str | None = None,
    ) -> ContainerExecutionResult:
        """Runs a command inside an isolated Docker container."""
        return await self.driver.run_in_sandbox(
            command=command,
            workspace_dir=workspace_dir,
            timeout=timeout,
            network_enabled=network_enabled,
            image=image,
        )
