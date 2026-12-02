"""
============================================
Multi-Agent Collaborative Reasoning API Routes (Phase 7)
============================================
Exposes REST endpoints under /api/v1/reasoning/...
- POST /api/v1/reasoning/{challenge_id}/run
- GET  /api/v1/reasoning/agents
- GET  /api/v1/reasoning/agents/{agent_name}/memory
- GET  /api/v1/reasoning/sessions
- GET  /api/v1/reasoning/sessions/{session_id}
- GET  /api/v1/reasoning/{challenge_id}/latest
============================================
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.database.models.user import User
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.dependencies.auth import get_current_active_user
from app.dependencies.database import get_uow
from app.schemas.reasoning import (
    AgentMemoryItemResponse,
    AgentSessionResponse,
    CollaborativeSessionDetailResponse,
    ExpertCatalogItemResponse,
    MultiAgentRunRequest,
)
from app.services.reasoning_service import ReasoningService

router = APIRouter()


@router.post(
    "/{challenge_id}/run",
    response_model=CollaborativeSessionDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Run Multi-Agent Collaborative Reasoning",
    description=(
        "Launches collaborative LangGraph reasoning across 8 cybersecurity specialist agents, "
        "calibrates confidence, resolves conflicts via the Judge Agent, and generates a solving plan."
    ),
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
    description="Returns all 8 specialist cybersecurity agents, capabilities, and toolkits.",
)
async def list_expert_agents(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
) -> list[ExpertCatalogItemResponse]:
    return ReasoningService.list_expert_catalog()


@router.get(
    "/agents/{agent_name}/memory",
    response_model=list[AgentMemoryItemResponse],
    summary="Get Agent Experiential Memory",
    description="Retrieves stored past reasoning, mistakes, and approaches for a specialist agent.",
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
    summary="Get Reasoning Session Details",
    description="Retrieves full reasoning timeline, confidence graph, Judge arbitration, and plan.",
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
    summary="Get Latest Reasoning Session for Challenge",
)
async def get_latest_reasoning(
    challenge_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> CollaborativeSessionDetailResponse:
    async with uow:
        service = ReasoningService(uow)
        return await service.get_latest_for_challenge(challenge_id)
