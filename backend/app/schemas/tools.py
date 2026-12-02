"""
============================================
Tool Execution Engine Schemas
============================================
Pydantic v2 schemas for structured execution requests, job telemetry,
parsed outputs, logs, metrics, and registry metadata.
============================================
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ToolExecuteRequest(BaseModel):
    """Payload to request secure execution of a tool inside Docker sandbox."""

    challenge_id: int = Field(description="Target challenge ID")
    tool_name: str = Field(description="Name of the security tool (e.g. 'readelf', 'strings', 'nmap')")
    target_file: str | None = Field(default=None, description="Relative path of file inside challenge workspace")
    arguments: list[str] = Field(default_factory=list, description="Approved command-line arguments")
    timeout_seconds: int | None = Field(default=None, description="Execution timeout override in seconds")


class ExecutionJobResponse(BaseModel):
    """Status and telemetry of a sandbox tool execution job."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    challenge_id: int
    workspace_id: int | None = None
    tool_name: str
    status: str
    requested_args: list[str] = Field(default_factory=list)
    sanitized_command: str
    container_id: str | None = None
    timeout_seconds: int
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
    created_at: datetime


class ToolResultResponse(BaseModel):
    """Parsed output and normalized intelligence returned from tool execution."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    tool_name: str
    version: str | None = None
    status: str = "SUCCESS"
    exit_code: int
    stdout: str
    stderr: str
    parsed_results: dict[str, Any] = Field(default_factory=dict)
    recommendations: list[str] = Field(default_factory=list)
    execution_time_ms: int
    created_at: datetime


class ExecutionHistoryResponse(BaseModel):
    """Historical audit record for compliance and AI learning."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    challenge_id: int
    tool_name: str
    status: str
    exit_code: int
    duration_ms: int
    resource_usage: dict[str, Any] = Field(default_factory=dict)
    initiated_by: str
    created_at: datetime


class ExecutionLogResponse(BaseModel):
    """Granular execution log entry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    log_level: str
    source: str
    message: str
    timestamp: datetime


class ExecutionMetricResponse(BaseModel):
    """Container resource utilization telemetry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    cpu_percent: float
    memory_mb: float
    memory_limit_mb: float
    disk_read_mb: float
    disk_write_mb: float
    network_rx_kb: float
    network_tx_kb: float
    duration_ms: int


class ToolMetadataResponse(BaseModel):
    """Metadata describing registered security tools and execution constraints."""

    name: str
    category: str
    description: str
    risk_level: str
    default_timeout: int
    docker_image: str
    network_enabled: bool
    allowed_args: list[str] = Field(default_factory=list)
    forbidden_args: list[str] = Field(default_factory=list)
