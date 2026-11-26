"""
============================================
AI API Routes
============================================
Exposes REST endpoints for the Explainable Multi-Agent AI Classification Engine:
- POST /api/v1/ai/classify/{challenge_id}
- GET /api/v1/ai/jobs
- GET /api/v1/ai/jobs/{id}
- GET /api/v1/ai/classification/{challenge_id}
- GET /api/v1/ai/reasoning/{challenge_id}
- GET /api/v1/ai/providers
============================================
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.database.models.user import User
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.dependencies.auth import get_current_active_user
from app.dependencies.database import get_uow
from app.schemas.ai import (
    AIClassifyRequest,
    AIDecisionResponse,
    AIJobResponse,
    AIReasoningResponse,
    ClassificationSummaryResponse,
    ProviderInfoResponse,
)
from app.services.ai_service import ClassificationService

router = APIRouter()


@router.post(
    "/classify/{challenge_id}",
    response_model=ClassificationSummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Classify CTF Challenge with Multi-Agent AI",
    description=(
        "Executes the LangGraph multi-agent pipeline: Evidence Reader -> Classifier Agent -> "
        "Confidence Calibration -> SOC Lead Judge -> Specialist Selector -> Strategy Planner."
    ),
)
async def classify_challenge(
    challenge_id: int,
    request: AIClassifyRequest = AIClassifyRequest(),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> ClassificationSummaryResponse:
    """Triggers autonomous AI classification and generates XAI reasoning trail."""
    async with uow:
        service = ClassificationService(uow)
        return await service.classify_challenge(
            challenge_id=challenge_id,
            provider_name=request.provider,
            model_name=request.model,
        )


@router.get(
    "/jobs",
    response_model=list[AIJobResponse],
    summary="List AI Jobs",
    description="Lists all multi-agent AI execution jobs, optionally filtered by challenge ID.",
)
async def list_ai_jobs(
    challenge_id: int | None = Query(default=None, description="Filter by challenge ID"),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[AIJobResponse]:
    """Returns AI job execution history."""
    async with uow:
        service = ClassificationService(uow)
        return await service.list_jobs(challenge_id=challenge_id)


@router.get(
    "/jobs/{id}",
    response_model=AIJobResponse,
    summary="Get AI Job Status",
    description="Retrieves the status, metrics, and telemetry for a specific AI job.",
)
async def get_ai_job(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> AIJobResponse:
    """Returns details of an AI execution job."""
    async with uow:
        service = ClassificationService(uow)
        return await service.get_job(id)


@router.get(
    "/classification/{challenge_id}",
    response_model=AIDecisionResponse,
    summary="Get Latest Classification Decision",
    description="Retrieves the most recent AI classification verdict, category, and strategy for a challenge.",
)
async def get_latest_classification(
    challenge_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> AIDecisionResponse:
    """Returns the latest AI classification decision."""
    async with uow:
        service = ClassificationService(uow)
        return await service.get_latest_decision(challenge_id)


@router.get(
    "/reasoning/{challenge_id}",
    response_model=list[AIReasoningResponse],
    summary="Get XAI Reasoning Trail",
    description="Returns the step-by-step Explainable AI (XAI) thought trail from all agents in the pipeline.",
)
async def get_reasoning_trail(
    challenge_id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[AIReasoningResponse]:
    """Returns the granular XAI reasoning trail."""
    async with uow:
        service = ClassificationService(uow)
        return await service.get_reasoning_trail(challenge_id)


@router.get(
    "/providers",
    response_model=list[ProviderInfoResponse],
    summary="List Supported LLM Providers",
    description="Lists all supported cloud and local LLM providers, their configured models, and availability status.",
)
async def get_providers(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
) -> list[ProviderInfoResponse]:
    """Returns supported LLM provider configurations."""
    return ClassificationService.get_providers_info()
