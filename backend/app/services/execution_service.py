"""
============================================
Tool Execution Service
============================================
Core engine orchestrating tool validation, sandbox execution, output normalization,
and persistent telemetry across the platform.
============================================
"""

import logging
from datetime import UTC, datetime
from pathlib import Path

from fastapi import HTTPException, status

from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.sandbox.docker_config import SandboxConfig
from app.sandbox.security_validator import SecurityValidationError
from app.schemas.tools import (
    ExecutionHistoryResponse,
    ExecutionJobResponse,
    ExecutionLogResponse,
    ExecutionMetricResponse,
    ToolExecuteRequest,
    ToolMetadataResponse,
    ToolResultResponse,
)
from app.services.docker_service import DockerService
from app.services.metrics_service import MetricsService
from app.services.output_parser_service import OutputParserService
from app.services.sandbox_service import SandboxService
from app.services.tool_registry_service import ToolRegistryService
from app.services.tool_validation_service import ToolValidationService

logger = logging.getLogger(__name__)


class ExecutionService:
    """Service governing cybersecurity tool execution inside Docker sandboxes."""

    def __init__(
        self,
        uow: AbstractUnitOfWork,
        sandbox_service: SandboxService | None = None,
        docker_service: DockerService | None = None,
    ):
        self.uow = uow
        self.docker = docker_service or DockerService(SandboxConfig())
        self.sandbox = sandbox_service or SandboxService(SandboxConfig())
        self.metrics = MetricsService(uow)

    async def execute_tool(
        self,
        request: ToolExecuteRequest,
        initiated_by: str = "AI_AGENT",
    ) -> ToolResultResponse:
        """
        Executes a requested security tool inside an isolated container sandbox.
        """
        # 1. Verify Challenge and Workspace exist
        challenge = await self.uow.challenges.get_by_id(request.challenge_id)
        if not challenge:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Challenge with ID {request.challenge_id} not found",
            )

        workspace = await self.uow.workspaces.get_by_challenge_id(request.challenge_id)
        if not workspace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No workspace initialized for challenge {request.challenge_id}",
            )

        workspace_path = Path(workspace.workspace_dir)

        # 2. Retrieve tool wrapper from registry
        wrapper = ToolRegistryService.get_tool(request.tool_name)
        allowed_tools = ToolRegistryService.get_allowed_tool_names()
        if not wrapper:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown tool '{request.tool_name}'. Available: {sorted(allowed_tools)}",
            )

        # 3. Security validation (global + per-tool + workspace path)
        try:
            _, clean_args, valid_target = ToolValidationService.validate_execution_request(
                tool_name=request.tool_name,
                allowed_tools=allowed_tools,
                wrapper=wrapper,
                user_args=request.arguments,
                workspace_dir=workspace_path,
                target_file=request.target_file,
            )
        except SecurityValidationError as val_err:
            logger.warning(f"Security validation blocked command execution: {val_err}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Security Policy Rejection: {val_err}",
            ) from val_err

        # Relative path of target file inside container /workspace
        rel_target = (
            str(valid_target.relative_to(workspace_path)).replace("\\", "/")
            if valid_target
            else None
        )

        # 4. Build sanitized command array
        command = wrapper.build_command(target_file=rel_target, user_args=clean_args)
        sanitized_cmd_str = " ".join(command)
        timeout_sec = request.timeout_seconds or wrapper.default_timeout

        # 5. Create ExecutionJob in database
        job = await self.uow.execution_jobs.create(
            challenge_id=challenge.id,
            workspace_id=workspace.id,
            tool_name=wrapper.name,
            status="RUNNING",
            requested_args=request.arguments,
            target_files=[rel_target] if rel_target else [],
            sanitized_command=sanitized_cmd_str,
            timeout_seconds=timeout_sec,
            started_at=datetime.now(UTC),
        )
        await self.uow.commit()

        # 6. Execute in Docker sandbox
        exec_result = await self.sandbox.execute_in_sandbox(
            command=command,
            workspace_dir=workspace_path,
            timeout=timeout_sec,
            network_enabled=wrapper.network_enabled,
            image=wrapper.docker_image,
        )

        job_status = "COMPLETED" if exec_result.exit_code == 0 else "FAILED"
        if exec_result.timed_out:
            job_status = "TIMED_OUT"

        # 7. Normalize tool output
        normalized = OutputParserService.parse_and_normalize(
            wrapper=wrapper,
            exit_code=exec_result.exit_code,
            stdout=exec_result.stdout,
            stderr=exec_result.stderr,
            duration_ms=exec_result.duration_ms,
        )

        # 8. Persist ToolResult
        result_record = await self.uow.tool_results.create(
            job_id=job.id,
            tool_name=wrapper.name,
            version=normalized.get("version", "1.0.0"),
            exit_code=exec_result.exit_code,
            stdout=exec_result.stdout,
            stderr=exec_result.stderr,
            parsed_results=normalized.get("parsed_results", {}),
            recommendations=normalized.get("recommendations", []),
            execution_time_ms=exec_result.duration_ms,
        )

        # 9. Persist ExecutionHistory
        await self.uow.execution_history.create(
            job_id=job.id,
            challenge_id=challenge.id,
            tool_name=wrapper.name,
            status=job_status,
            exit_code=exec_result.exit_code,
            duration_ms=exec_result.duration_ms,
            resource_usage={
                "cpu_percent": exec_result.cpu_percent,
                "memory_mb": exec_result.memory_mb,
            },
            initiated_by=initiated_by,
        )

        # 10. Persist ExecutionMetric
        await self.metrics.record_metrics(job_id=job.id, exec_result=exec_result)

        # 11. Persist ExecutionLog
        await self.uow.execution_logs.create(
            job_id=job.id,
            log_level="INFO" if exec_result.exit_code == 0 else "ERROR",
            source="SANDBOX",
            message=(
                f"Command '{sanitized_cmd_str}' exited with code "
                f"{exec_result.exit_code} in {exec_result.duration_ms}ms."
            ),
            timestamp=datetime.now(UTC),
        )

        # 12. Finalize ExecutionJob
        await self.uow.execution_jobs.update(
            job,
            status=job_status,
            container_id=exec_result.container_id,
            completed_at=datetime.now(UTC),
            error_message=exec_result.stderr if exec_result.exit_code != 0 else None,
        )
        await self.uow.commit()

        return ToolResultResponse.model_validate(result_record)

    async def list_jobs(self, challenge_id: int | None = None) -> list[ExecutionJobResponse]:
        """Lists execution jobs with optional challenge filter."""
        if challenge_id:
            jobs = await self.uow.execution_jobs.get_by_challenge_id(challenge_id)
        else:
            jobs = await self.uow.execution_jobs.list(limit=50)
        return [ExecutionJobResponse.model_validate(j) for j in jobs]

    async def get_job(self, job_id: int) -> ExecutionJobResponse:
        """Retrieves a specific execution job by its ID."""
        job = await self.uow.execution_jobs.get_by_id(job_id)
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Execution Job {job_id} not found",
            )
        return ExecutionJobResponse.model_validate(job)

    async def get_result(self, job_id: int) -> ToolResultResponse:
        """Retrieves formatted output and parsed results for a job."""
        res = await self.uow.tool_results.get_by_job_id(job_id)
        if not res:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No results found for execution job {job_id}",
            )
        return ToolResultResponse.model_validate(res)

    async def get_logs(self, job_id: int) -> list[ExecutionLogResponse]:
        """Retrieves execution logs for a specific job."""
        logs = await self.uow.execution_logs.get_by_job_id(job_id)
        return [ExecutionLogResponse.model_validate(entry) for entry in logs]

    async def get_metrics(self, job_id: int) -> ExecutionMetricResponse:
        """Retrieves performance metrics for a specific job."""
        metric = await self.metrics.get_job_metrics(job_id)
        return ExecutionMetricResponse.model_validate(metric)

    async def list_history(self, challenge_id: int | None = None) -> list[ExecutionHistoryResponse]:
        """Lists historical execution audit logs."""
        if challenge_id:
            records = await self.uow.execution_history.get_by_challenge_id(challenge_id)
        else:
            records = await self.uow.execution_history.list(limit=50)
        return [ExecutionHistoryResponse.model_validate(r) for r in records]

    @staticmethod
    def list_registry() -> list[ToolMetadataResponse]:
        """Returns metadata of all registered security tools."""
        catalog = ToolRegistryService.list_catalog()
        return [ToolMetadataResponse.model_validate(t) for t in catalog]
