"""
============================================
Analysis API Routes
============================================
Exposes REST endpoints for the Static Analysis & Challenge Intelligence Engine:
- POST /api/v1/analysis/{challenge_id}/start
- GET /api/v1/analysis/{id}
- GET /api/v1/analysis/{id}/results
- GET /api/v1/analysis/{id}/plugins
- GET /api/v1/analysis/{id}/evidence
- GET /api/v1/analysis/{id}/iocs
- GET /api/v1/analysis/{id}/summary
============================================
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.database.models.user import User
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.dependencies.auth import get_current_active_user
from app.dependencies.database import get_uow
from app.schemas.analysis import (
    AnalysisJobResponse,
    AnalysisJobStartRequest,
    AnalysisResultResponse,
    AnalysisSummaryResponse,
    EvidenceResponse,
    IndicatorResponse,
    PluginResponse,
)
from app.services.analysis_service import AnalysisService
from app.services.plugin_service import PluginService

router = APIRouter()


@router.post(
    "/{challenge_id}/start",
    response_model=AnalysisJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start Static Analysis",
    description="Launches the Static Analysis & Challenge Intelligence pipeline on the challenge workspace.",
)
async def start_analysis(
    challenge_id: int,
    request: AnalysisJobStartRequest = AnalysisJobStartRequest(),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> AnalysisJobResponse:
    """Triggers static analysis pipeline across all files in the challenge workspace."""
    async with uow:
        job = await AnalysisService.start_analysis(
            uow=uow,
            challenge_id=challenge_id,
            request=request,
        )
        return AnalysisJobResponse.model_validate(job)


@router.get(
    "/{id}",
    response_model=AnalysisJobResponse,
    summary="Get Analysis Job Status",
    description="Retrieves the status, progress metrics, and summary of a static analysis job.",
)
async def get_analysis_job(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> AnalysisJobResponse:
    """Returns analysis job metadata and status."""
    async with uow:
        job = await AnalysisService.get_job(uow=uow, job_id=id)
        return AnalysisJobResponse.model_validate(job)


@router.get(
    "/{id}/results",
    response_model=list[AnalysisResultResponse],
    summary="Get Normalized Analysis Results",
    description="Retrieves standardized JSON results produced by each executed analysis plugin.",
)
async def get_analysis_results(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[AnalysisResultResponse]:
    """Returns all normalized plugin outputs."""
    async with uow:
        results = await AnalysisService.get_job_results(uow=uow, job_id=id)
        return [AnalysisResultResponse.model_validate(r) for r in results]


@router.get(
    "/{id}/plugins",
    response_model=list[PluginResponse],
    summary="Get Executed / Registered Plugins",
    description="Lists all analysis plugins registered in the catalog and active during analysis.",
)
async def get_analysis_plugins(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[PluginResponse]:
    """Lists registered analysis plugins."""
    async with uow:
        # Verify job exists
        await AnalysisService.get_job(uow=uow, job_id=id)
        plugins = await PluginService.list_plugins(uow=uow)
        return [PluginResponse.model_validate(p) for p in plugins]


@router.get(
    "/{id}/evidence",
    response_model=list[EvidenceResponse],
    summary="Get Structured Evidence",
    description="Retrieves technical evidence items scored by severity and weight.",
)
async def get_analysis_evidence(
    id: int,
    category: Annotated[str | None, Query(description="Filter by evidence category")] = None,
    min_severity: Annotated[
        str | None,
        Query(description="Filter by minimum severity (INFO, LOW, MEDIUM, HIGH, CRITICAL)"),
    ] = None,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[EvidenceResponse]:
    """Returns structured technical evidence."""
    async with uow:
        evidence = await AnalysisService.get_job_evidence(
            uow=uow,
            job_id=id,
            category=category,
            min_severity=min_severity,
        )
        return [EvidenceResponse.model_validate(e) for e in evidence]


@router.get(
    "/{id}/iocs",
    response_model=list[IndicatorResponse],
    summary="Get Indicators of Compromise (IOCs)",
    description="Retrieves discovered CTF flags, IPs, URLs, domains, hashes, and keys.",
)
async def get_analysis_iocs(
    id: int,
    indicator_type: Annotated[
        str | None,
        Query(description="Filter by indicator type (FLAG, IP, URL, HASH, etc.)"),
    ] = None,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[IndicatorResponse]:
    """Returns discovered IOCs and flags."""
    async with uow:
        iocs = await AnalysisService.get_job_iocs(
            uow=uow,
            job_id=id,
            indicator_type=indicator_type,
        )
        return [IndicatorResponse.model_validate(i) for i in iocs]


@router.get(
    "/{id}/summary",
    response_model=AnalysisSummaryResponse,
    summary="Get AI-Ready Analysis Summary",
    description="Retrieves executive and technical intelligence summary prepared for AI classification and reasoning.",
)
async def get_analysis_summary(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> AnalysisSummaryResponse:
    """Returns consolidated analysis intelligence summary."""
    async with uow:
        return await AnalysisService.get_job_summary(uow=uow, job_id=id)
