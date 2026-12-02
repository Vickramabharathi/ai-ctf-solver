"""
============================================
Autonomous Solver API Routes (Phase 10)
============================================
Endpoints mounted at /api/v1/solver:
- POST /start/{challenge_id}
- GET  /metrics
- GET  /{session_id}
- GET  /{session_id}/timeline
- GET  /{session_id}/verification
- GET  /{session_id}/writeup
- POST /{session_id}/stop
============================================
"""

from typing import Annotated

from fastapi import APIRouter, Body, Depends

from app.database.models.user import User
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.dependencies.auth import get_current_active_user
from app.dependencies.database import get_uow
from app.schemas.solver import (
    AggregateSolverMetricsResponse,
    SolverSessionResponse,
    SolverStartRequest,
    SolverTimelineResponse,
    SolverVerificationBundleResponse,
    WriteupResponse,
)
from app.services.solver_service import (
    ChallengeSolverService,
    CompletionService,
    SolutionHistoryService,
    VerificationService,
    WriteupService,
)

router = APIRouter()


@router.post(
    "/start/{challenge_id}",
    response_model=SolverSessionResponse,
    summary="Start Autonomous CTF Solving Workflow",
)
async def start_solver(
    challenge_id: int,
    request: SolverStartRequest | None = Body(default=None),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> SolverSessionResponse:
    async with uow:
        service = ChallengeSolverService(uow)
        return await service.start_autonomous_solve(
            challenge_id=challenge_id,
            request=request,
            actor_user_id=current_user.id if current_user else None,
        )


# Literal route MUST stay before /{session_id:int}
@router.get(
    "/metrics",
    response_model=AggregateSolverMetricsResponse,
    summary="Get Autonomous Solver Performance & Quality Metrics",
)
async def get_solver_metrics(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> AggregateSolverMetricsResponse:
    async with uow:
        return await CompletionService(uow).get_aggregate_metrics()


@router.get(
    "/{session_id:int}",
    response_model=SolverSessionResponse,
    summary="Get Autonomous Solver Session Details",
)
async def get_solver_session(
    session_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> SolverSessionResponse:
    async with uow:
        return await ChallengeSolverService(uow).get_session(session_id)


@router.get(
    "/{session_id:int}/timeline",
    response_model=SolverTimelineResponse,
    summary="Get Execution Timeline & Solution History Steps",
)
async def get_solver_timeline(
    session_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> SolverTimelineResponse:
    async with uow:
        return await SolutionHistoryService(uow).get_timeline(session_id)


@router.get(
    "/{session_id:int}/verification",
    response_model=SolverVerificationBundleResponse,
    summary="Get Independent Flag Verification Evidence",
)
async def get_solver_verification(
    session_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> SolverVerificationBundleResponse:
    async with uow:
        return await VerificationService(uow).get_verification_bundle(session_id)


@router.get(
    "/{session_id:int}/writeup",
    response_model=WriteupResponse,
    summary="Get Generated Write-up with Markdown, HTML, and PDF Exports",
)
async def get_solver_writeup(
    session_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> WriteupResponse:
    async with uow:
        return await WriteupService(uow).get_writeup(session_id)


@router.post(
    "/{session_id:int}/stop",
    response_model=SolverSessionResponse,
    summary="Stop an Autonomous Solving Session",
)
async def stop_solver_session(
    session_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> SolverSessionResponse:
    async with uow:
        return await ChallengeSolverService(uow).stop_session(
            session_id=session_id,
            actor_user_id=current_user.id if current_user else None,
        )
