"""
============================================
Tool Execution API Routes
============================================
Exposes REST endpoints for the Autonomous Security Tool Execution Engine:
- POST /api/v1/tools/execute
- GET /api/v1/tools/jobs
- GET /api/v1/tools/jobs/{id}
- GET /api/v1/tools/results/{id}
- GET /api/v1/tools/logs/{id}
- GET /api/v1/tools/metrics/{id}
- GET /api/v1/tools/history
- GET /api/v1/tools/registry
============================================
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.database.models.user import User
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.dependencies.auth import get_current_active_user
from app.dependencies.database import get_uow
from app.schemas.tools import (
    ExecutionHistoryResponse,
    ExecutionJobResponse,
    ExecutionLogResponse,
    ExecutionMetricResponse,
    ToolExecuteRequest,
    ToolMetadataResponse,
    ToolResultResponse,
)
from app.services.execution_service import ExecutionService

router = APIRouter()


@router.post(
    "/execute",
    response_model=ToolResultResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute Security Tool in Docker Sandbox",
    description=(
        "Safely executes a whitelisted cybersecurity tool inside an isolated, "
        "resource-throttled Docker container with mounted workspace and captured telemetry."
    ),
)
async def execute_tool(
    request: ToolExecuteRequest,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> ToolResultResponse:
    """Validates parameters, runs tool inside sandbox, and returns normalized JSON."""
    async with uow:
        service = ExecutionService(uow)
        initiated_by = current_user.username if current_user else "AI_AGENT"
        return await service.execute_tool(request=request, initiated_by=initiated_by)


@router.get(
    "/jobs",
    response_model=list[ExecutionJobResponse],
    summary="List Execution Jobs",
    description="Lists all tool execution jobs, optionally filtered by challenge ID.",
)
async def list_jobs(
    challenge_id: int | None = Query(default=None, description="Filter by challenge ID"),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[ExecutionJobResponse]:
    """Returns tool execution jobs."""
    async with uow:
        service = ExecutionService(uow)
        return await service.list_jobs(challenge_id=challenge_id)


@router.get(
    "/jobs/{id}",
    response_model=ExecutionJobResponse,
    summary="Get Execution Job Status",
    description="Retrieves status, parameters, and telemetry for a specific execution job.",
)
async def get_job(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> ExecutionJobResponse:
    """Returns details of an execution job."""
    async with uow:
        service = ExecutionService(uow)
        return await service.get_job(id)


@router.get(
    "/results/{id}",
    response_model=ToolResultResponse,
    summary="Get Tool Execution Result",
    description="Retrieves parsed stdout/stderr, structured JSON intelligence, and recommendations for a job.",
)
async def get_result(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> ToolResultResponse:
    """Returns parsed tool execution output."""
    async with uow:
        service = ExecutionService(uow)
        return await service.get_result(id)


@router.get(
    "/logs/{id}",
    response_model=list[ExecutionLogResponse],
    summary="Get Tool Execution Logs",
    description="Retrieves chronological execution log events for a job.",
)
async def get_logs(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[ExecutionLogResponse]:
    """Returns execution log entries."""
    async with uow:
        service = ExecutionService(uow)
        return await service.get_logs(id)


@router.get(
    "/metrics/{id}",
    response_model=ExecutionMetricResponse,
    summary="Get Tool Execution Metrics",
    description="Retrieves CPU, memory, disk, and network utilization metrics for a job.",
)
async def get_metrics(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> ExecutionMetricResponse:
    """Returns container performance metrics."""
    async with uow:
        service = ExecutionService(uow)
        return await service.get_metrics(id)


@router.get(
    "/history",
    response_model=list[ExecutionHistoryResponse],
    summary="List Execution History",
    description="Returns audit trail of past tool runs, resource consumption, and exit codes.",
)
async def list_history(
    challenge_id: int | None = Query(default=None, description="Filter by challenge ID"),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[ExecutionHistoryResponse]:
    """Returns historical execution audit records."""
    async with uow:
        service = ExecutionService(uow)
        return await service.list_history(challenge_id=challenge_id)


@router.get(
    "/registry",
    response_model=list[ToolMetadataResponse],
    summary="List Registered Security Tools",
    description="Returns all 20+ registered tools, categories, risk levels, and permitted arguments.",
)
async def list_registry(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
) -> list[ToolMetadataResponse]:
    """Returns all registered cybersecurity tools."""
    return ExecutionService.list_registry()
