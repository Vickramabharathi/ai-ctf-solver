"""
============================================
Reasoning API Routes (Phases 7 & 8)
============================================
Phase 7 Multi-Agent Collaborative Endpoints:
- POST /api/v1/reasoning/{challenge_id}/run
- GET  /api/v1/reasoning/agents
- GET  /api/v1/reasoning/agents/{agent_name}/memory
- GET  /api/v1/reasoning/sessions
- GET  /api/v1/reasoning/sessions/{session_id}
- GET  /api/v1/reasoning/{challenge_id}/latest

Phase 8 Self-Correcting Reasoning & Strategy Optimization Endpoints:
- POST /api/v1/reasoning/{challenge_id}/start
- GET  /api/v1/reasoning/{session_id}
- GET  /api/v1/reasoning/{session_id}/attempts
- GET  /api/v1/reasoning/{session_id}/failures
- GET  /api/v1/reasoning/{session_id}/strategies
- POST /api/v1/reasoning/{session_id}/approve
- POST /api/v1/reasoning/{session_id}/stop
============================================
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.database.models.user import User
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.dependencies.auth import get_current_active_user
from app.dependencies.database import get_uow
from app.reasoning.orchestrator import ReasoningOrchestrator
from app.schemas.reasoning import (
    AgentMemoryItemResponse,
    AgentSessionResponse,
    CollaborativeSessionDetailResponse,
    ExpertCatalogItemResponse,
    MultiAgentRunRequest,
)
from app.schemas.self_correction import (
    ApproveSessionRequest,
    FailureRecordResponse,
    ReasoningAttemptResponse,
    ReasoningSessionDetailResponse,
    SelfCorrectStartRequest,
    StopSessionRequest,
    StrategyHistoryResponse,
)
from app.services.reasoning_service import ReasoningService

router = APIRouter()


# ============================================
# Phase 7 Endpoints
# ============================================


@router.post(
    "/{challenge_id}/run",
    response_model=CollaborativeSessionDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Run Multi-Agent Collaborative Reasoning (Phase 7)",
)
async def run_collaborative_reasoning(
    challenge_id: int,
    request: MultiAgentRunRequest = MultiAgentRunRequest(),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> CollaborativeSessionDetailResponse:
    async with uow:
        service = ReasoningService(uow)
        return await service.run_collaborative_reasoning(
            challenge_id=challenge_id,
            target_agents=request.agents,
            provider_name=request.provider,
            model_name=request.model,
        )


@router.get(
    "/agents",
    response_model=list[ExpertCatalogItemResponse],
    summary="List Registered Expert Agents",
)
async def list_expert_agents(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
) -> list[ExpertCatalogItemResponse]:
    return ReasoningService.list_expert_catalog()


@router.get(
    "/agents/{agent_name}/memory",
    response_model=list[AgentMemoryItemResponse],
    summary="Get Agent Experiential Memory",
)
async def get_agent_memory(
    agent_name: str,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[AgentMemoryItemResponse]:
    async with uow:
        service = ReasoningService(uow)
        return await service.get_agent_memory(agent_name)


@router.get(
    "/sessions",
    response_model=list[AgentSessionResponse],
    summary="List Multi-Agent Reasoning Sessions",
)
async def list_sessions(
    challenge_id: int | None = Query(default=None, description="Filter by challenge ID"),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[AgentSessionResponse]:
    async with uow:
        service = ReasoningService(uow)
        return await service.list_sessions(challenge_id=challenge_id)


@router.get(
    "/sessions/{session_id}",
    response_model=CollaborativeSessionDetailResponse,
    summary="Get Collaborative Reasoning Session Details",
)
async def get_session_detail(
    session_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> CollaborativeSessionDetailResponse:
    async with uow:
        service = ReasoningService(uow)
        return await service.get_session_detail(session_id)


@router.get(
    "/{challenge_id}/latest",
    response_model=CollaborativeSessionDetailResponse,
    summary="Get Latest Collaborative Reasoning Session for Challenge",
)
async def get_latest_reasoning(
    challenge_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> CollaborativeSessionDetailResponse:
    async with uow:
        service = ReasoningService(uow)
        return await service.get_latest_for_challenge(challenge_id)


# ============================================
# Phase 8 Self-Correcting Reasoning Endpoints
# ============================================


@router.post(
    "/{challenge_id}/start",
    response_model=ReasoningSessionDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Start Self-Correcting Reasoning Loop (Phase 8)",
)
async def start_self_correcting_session(
    challenge_id: int,
    request: SelfCorrectStartRequest = SelfCorrectStartRequest(),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> ReasoningSessionDetailResponse:
    async with uow:
        orchestrator = ReasoningOrchestrator(uow)
        return await orchestrator.start_session(challenge_id=challenge_id, request=request)


@router.get(
    "/{session_id:int}",
    response_model=ReasoningSessionDetailResponse,
    summary="Get Self-Correcting Reasoning Session",
)
async def get_self_correcting_session(
    session_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> ReasoningSessionDetailResponse:
    async with uow:
        orchestrator = ReasoningOrchestrator(uow)
        return await orchestrator.get_session_detail(session_id)


@router.get(
    "/{session_id:int}/attempts",
    response_model=list[ReasoningAttemptResponse],
    summary="List Session Reasoning Attempts",
)
async def get_session_attempts(
    session_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[ReasoningAttemptResponse]:
    async with uow:
        orchestrator = ReasoningOrchestrator(uow)
        return await orchestrator.get_attempts(session_id)


@router.get(
    "/{session_id:int}/failures",
    response_model=list[FailureRecordResponse],
    summary="List Session Failure Diagnostics",
)
async def get_session_failures(
    session_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[FailureRecordResponse]:
    async with uow:
        orchestrator = ReasoningOrchestrator(uow)
        return await orchestrator.get_failures(session_id)


@router.get(
    "/{session_id:int}/strategies",
    response_model=list[StrategyHistoryResponse],
    summary="List Session Adaptive Strategies",
)
async def get_session_strategies(
    session_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[StrategyHistoryResponse]:
    async with uow:
        orchestrator = ReasoningOrchestrator(uow)
        return await orchestrator.get_strategies(session_id)


@router.post(
    "/{session_id:int}/approve",
    response_model=ReasoningSessionDetailResponse,
    summary="Approve Checkpoint and Resume Reasoning",
)
async def approve_self_correcting_session(
    session_id: int,
    request: ApproveSessionRequest = ApproveSessionRequest(),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> ReasoningSessionDetailResponse:
    async with uow:
        orchestrator = ReasoningOrchestrator(uow)
        return await orchestrator.approve_session(
            session_id=session_id,
            user_confirmed_flag=request.user_confirmed_flag,
        )


@router.post(
    "/{session_id:int}/stop",
    response_model=ReasoningSessionDetailResponse,
    summary="Stop Self-Correcting Reasoning Session",
)
async def stop_self_correcting_session(
    session_id: int,
    request: StopSessionRequest = StopSessionRequest(),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> ReasoningSessionDetailResponse:
    async with uow:
        orchestrator = ReasoningOrchestrator(uow)
        return await orchestrator.stop_session(
            session_id=session_id,
            reason=request.reason,
        )
