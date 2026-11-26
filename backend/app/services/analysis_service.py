"""
============================================
Analysis Service
============================================
Business logic layer for static analysis jobs.
Handles job scheduling, status polling, result retrieval,
evidence aggregation, and AI summary generation.
============================================
"""

import structlog

from app.analysis.orchestrator import AnalysisOrchestrator
from app.core.exceptions import NotFoundError
from app.database.models.analysis_job import AnalysisJob
from app.database.models.analysis_result import AnalysisResult
from app.database.models.evidence import Evidence
from app.database.models.indicator import Indicator
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.schemas.analysis import AnalysisJobStartRequest, AnalysisSummaryResponse
from app.services.plugin_service import PluginService

logger = structlog.get_logger(__name__)


class AnalysisService:
    """Service managing static analysis lifecycle and API queries."""

    @classmethod
    async def start_analysis(
        cls,
        uow: AbstractUnitOfWork,
        challenge_id: int,
        request: AnalysisJobStartRequest,
    ) -> AnalysisJob:
        """
        Validates challenge existence, creates an AnalysisJob, and executes analysis pipeline.
        """
        challenge = await uow.challenges.get_by_id(challenge_id)
        if not challenge:
            raise NotFoundError(f"Challenge with ID {challenge_id} does not exist")

        workspace = await uow.workspaces.get_by_challenge_id(challenge_id)
        if not workspace:
            raise NotFoundError(f"Workspace for challenge {challenge_id} not found")

        # Sync plugins in DB catalog
        await PluginService.sync_registry_with_db(uow)

        # Create new AnalysisJob record
        job = await uow.analysis_jobs.create(
            challenge_id=challenge_id,
            status="PENDING",
            summary={},
        )
        await uow.commit()

        # Run analysis through orchestrator
        return await AnalysisOrchestrator.run_analysis(
            uow=uow,
            job_id=job.id,
            challenge_id=challenge_id,
            enabled_plugins=request.enabled_plugins,
        )

    @classmethod
    async def get_job(cls, uow: AbstractUnitOfWork, job_id: int) -> AnalysisJob:
        """Retrieves an analysis job by ID."""
        job = await uow.analysis_jobs.get_by_id(job_id)
        if not job:
            raise NotFoundError(f"Analysis job with ID {job_id} not found")
        return job

    @classmethod
    async def get_job_results(
        cls, uow: AbstractUnitOfWork, job_id: int
    ) -> list[AnalysisResult]:
        """Retrieves normalized plugin results for a job."""
        await cls.get_job(uow, job_id)
        return await uow.analysis_results.list_by_job(job_id)

    @classmethod
    async def get_job_evidence(
        cls,
        uow: AbstractUnitOfWork,
        job_id: int,
        category: str | None = None,
        min_severity: str | None = None,
    ) -> list[Evidence]:
        """Retrieves structured evidence items discovered during a job."""
        await cls.get_job(uow, job_id)
        return await uow.evidence.list_by_job(job_id, category=category, min_severity=min_severity)

    @classmethod
    async def get_job_iocs(
        cls,
        uow: AbstractUnitOfWork,
        job_id: int,
        indicator_type: str | None = None,
    ) -> list[Indicator]:
        """Retrieves indicators of compromise and flags found in a job."""
        await cls.get_job(uow, job_id)
        return await uow.indicators.list_by_job(job_id, indicator_type=indicator_type)

    @classmethod
    async def get_job_summary(
        cls, uow: AbstractUnitOfWork, job_id: int
    ) -> AnalysisSummaryResponse:
        """
        Compiles high-level structured intelligence summary for downstream AI agents.
        """
        job = await cls.get_job(uow, job_id)
        evidence_items = await uow.evidence.list_by_job(job_id)
        flags = await uow.indicators.get_flags_by_job(job_id)

        key_findings = [f"{ev.title}: {ev.description}" for ev in evidence_items[:10]]
        all_recommendations: list[str] = []

        results = await uow.analysis_results.list_by_job(job_id)
        for r in results:
            if r.recommendations:
                all_recommendations.extend(r.recommendations)

        summary_dict = job.summary or {}

        return AnalysisSummaryResponse(
            job_id=job.id,
            challenge_id=job.challenge_id,
            status=job.status,
            started_at=job.started_at,
            completed_at=job.completed_at,
            total_files_analyzed=job.total_files_analyzed,
            total_evidence_count=job.total_evidence_count,
            total_iocs_found=job.total_iocs_found,
            flags_found=[f.value for f in flags],
            predicted_category=summary_dict.get("predicted_category", "misc"),
            category_scores=summary_dict.get("category_scores", {}),
            key_findings=key_findings,
            recommendations=list(dict.fromkeys(all_recommendations))[:15],
        )
