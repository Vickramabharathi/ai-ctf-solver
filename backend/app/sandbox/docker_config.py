"""
============================================
Sandbox Configuration
============================================
Defines security boundaries, resource quotas, and Docker container settings.
============================================
"""

from pydantic import BaseModel, Field


class SandboxConfig(BaseModel):
    """Execution constraints enforced on every container invocation."""

    cpu_quota: float = Field(default=1.0, description="CPU cores allocated to the sandbox container")
    memory_limit: str = Field(default="512m", description="Maximum memory allocation (e.g. 512m, 1g)")
    memory_limit_mb: float = 512.0
    disk_limit: str = Field(default="1g", description="Temporary storage limit")
    timeout_seconds: int = Field(default=60, description="Hard timeout before container kill")
    network_enabled: bool = Field(default=False, description="Whether network access is permitted")
    network_mode: str = Field(default="none", description="Docker network mode (none, bridge, host)")
    read_only_root: bool = Field(default=True, description="Enforce read-only root filesystem")
    cap_drop: list[str] = Field(default_factory=lambda: ["ALL"], description="Linux capabilities dropped")
    security_opts: list[str] = Field(
        default_factory=lambda: ["no-new-privileges:true"],
        description="Security options to prevent privilege escalation",
    )
    default_image: str = "ctf-tool-sandbox:latest"
