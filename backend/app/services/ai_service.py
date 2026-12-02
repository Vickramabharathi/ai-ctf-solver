"""
============================================
AI Classification Service
============================================
Orchestrates autonomous multi-agent analysis workflows, database persistence,
and audit trail management using LangGraph.
============================================
"""

import logging
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status

from app.agents.graph import build_classification_graph
from app.agents.state import ClassificationState
from app.ai.factory import get_llm_provider
from app.core.config import settings
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.schemas.ai import (
    AIDecisionResponse,
    AIJobResponse,
    AIReasoningResponse,
    ClassificationSummaryResponse,
    ProviderInfoResponse,
)

logger = logging.getLogger(__name__)


class ClassificationService:
    """Service handling multi-agent AI challenge classification and reasoning."""

    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow

    async def classify_challenge(
        self,
        challenge_id: int,
        provider_name: str | None = None,
        model_name: str | None = None,
    ) -> ClassificationSummaryResponse:
        """
        Runs the multi-agent classification pipeline against a challenge workspace.
        """
        start_time = time.time()

        # 1. Verify challenge exists
        challenge = await self.uow.challenges.get_by_id(challenge_id)
        if not challenge:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Challenge with ID {challenge_id} not found",
            )

        # 2. Gather challenge files
        files_data: list[dict[str, Any]] = []
        challenge_files = await self.uow.challenge_files.get_by_challenge_id(challenge_id)
        for cf in challenge_files:
            files_data.append(
                {
                    "filename": cf.filename,
                    "file_size": cf.file_size,
                    "mime_type": cf.mime_type,
                    "extension": Path(cf.filename).suffix.lstrip("."),
                    "sha256": cf.sha256,
                }
            )

        # 3. Gather latest static analysis evidence and IOCs
        latest_analysis = await self.uow.analysis_jobs.get_latest_for_challenge(challenge_id)
        static_evidence: dict[str, Any] = {}
        iocs_data: list[dict[str, Any]] = []

        if latest_analysis:
            static_evidence = latest_analysis.summary or {}
            indicators = await self.uow.indicators.get_by_job_id(latest_analysis.id)
            for ind in indicators:
                iocs_data.append(
                    {
                        "type": ind.indicator_type,
                        "value": ind.indicator_value,
                        "severity": ind.severity,
                        "context": ind.context,
                    }
                )
        else:
            # Fallback heuristic evidence if static analysis was not pre-run
            static_evidence = {
                "file_count": len(files_data),
                "primary_extensions": [f["extension"] for f in files_data if f["extension"]],
                "note": "Static analysis engine job not present; using filesystem metadata.",
            }

        # 4. Resolve provider and initialize AIJob
        provider = get_llm_provider(provider_name=provider_name, model_name=model_name)

        ai_job = await self.uow.ai_jobs.create(
            challenge_id=challenge_id,
            status="RUNNING",
            provider=provider.provider_name,
            model=provider.model_name,
            started_at=datetime.now(UTC),
            total_tokens=0,
            total_cost_usd=0.0,
            execution_time_ms=0,
            summary={},
        )
        await self.uow.commit()

        # 5. Build initial LangGraph state
        initial_state: ClassificationState = {
            "challenge_id": challenge_id,
            "challenge_title": challenge.title,
            "challenge_description": challenge.description or "",
            "files": files_data,
            "static_evidence": static_evidence,
            "iocs": iocs_data,
            "classifier_hypothesis": {},
            "confidence_score": 0.0,
            "confidence_breakdown": {},
            "judge_verdict": {},
            "primary_category": "Miscellaneous",
            "recommended_specialist": "MiscellaneousSpecialist",
            "solution_strategy": {},
            "reasoning_steps": [],
            "prompt_logs": [],
            "usage_logs": [],
            "total_tokens": 0,
            "total_cost_usd": 0.0,
            "errors": [],
            "job_id": ai_job.id,
        }

        # 6. Execute LangGraph workflow
        pipeline = build_classification_graph()
        try:
            final_state: dict[str, Any] = await pipeline.ainvoke(initial_state)
        except Exception as exc:
            logger.error(f"LangGraph execution failed: {exc}", exc_info=True)
            await self.uow.ai_jobs.update(
                ai_job,
                status="FAILED",
                error_message=str(exc),
                completed_at=datetime.now(UTC),
            )
            await self.uow.commit()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"AI Classification pipeline failed: {exc}",
            ) from exc

        execution_time_ms = int((time.time() - start_time) * 1000)

        # 7. Persist AIDecision
        classifier_hyp = final_state.get("classifier_hypothesis", {})
        judge_v = final_state.get("judge_verdict", {})
        primary_cat = final_state.get("primary_category", "Miscellaneous")
        conf_score = float(final_state.get("confidence_score", 0.85))
        reasoning_sum = classifier_hyp.get(
            "reasoning", judge_v.get("justification", "Classification determined via static evidence.")
        )

        await self.uow.ai_decisions.create(
            job_id=ai_job.id,
            challenge_id=challenge_id,
            decision_type="CLASSIFICATION",
            primary_category=primary_cat,
            confidence_score=conf_score,
            reasoning_summary=reasoning_sum,
            evidence_used=classifier_hyp.get("key_evidence", []),
            alternative_categories=classifier_hyp.get("alternative_categories", []),
            recommended_specialist=final_state.get("recommended_specialist"),
            solution_strategy=final_state.get("solution_strategy", {}),
            risks_and_pitfalls=classifier_hyp.get("risks", []),
            raw_decision=final_state.get("judge_verdict", {}),
        )

        # 8. Persist reasoning steps
        for step in final_state.get("reasoning_steps", []):
            await self.uow.ai_reasoning.create(
                job_id=ai_job.id,
                step_name=step.get("step_name", "reasoning_step"),
                agent_role=step.get("agent_role", "AI Agent"),
                reasoning_text=step.get("reasoning_text", ""),
                confidence_score=float(step.get("confidence_score", 1.0)),
                supporting_evidence=step.get("supporting_evidence", {}),
                alternatives_considered=step.get("alternatives_considered", []),
            )

        # 9. Persist Prompt History
        for p_log in final_state.get("prompt_logs", []):
            await self.uow.prompt_history.create(
                job_id=ai_job.id,
                prompt_name=p_log.get("prompt_name", "prompt"),
                prompt_version=p_log.get("prompt_version", "1.0.0"),
                system_prompt=p_log.get("system_prompt", ""),
                user_prompt=p_log.get("user_prompt", ""),
                response_text=p_log.get("response_text", ""),
                tokens_used=p_log.get("tokens_used", 0),
                model=p_log.get("model", provider.model_name),
            )

        # 10. Persist LLM Usage
        for u_log in final_state.get("usage_logs", []):
            await self.uow.llm_usage.create(
                job_id=ai_job.id,
                provider=u_log.get("provider", provider.provider_name),
                model=u_log.get("model", provider.model_name),
                prompt_tokens=u_log.get("prompt_tokens", 0),
                completion_tokens=u_log.get("completion_tokens", 0),
                total_tokens=u_log.get("total_tokens", 0),
                cost_usd=float(u_log.get("cost_usd", 0.0)),
                latency_ms=u_log.get("latency_ms", 0),
            )

        # 11. Persist Classification History
        await self.uow.classification_history.create(
            challenge_id=challenge_id,
            ai_job_id=ai_job.id,
            category=primary_cat,
            confidence=conf_score,
            model=provider.model_name,
            justification=reasoning_sum,
        )

        # 12. Finalize AIJob
        job_summary = {
            "primary_category": primary_cat,
            "confidence_score": conf_score,
            "recommended_specialist": final_state.get("recommended_specialist"),
            "steps_executed": len(final_state.get("reasoning_steps", [])),
            "errors": final_state.get("errors", []),
        }

        await self.uow.ai_jobs.update(
            ai_job,
            status="COMPLETED",
            total_tokens=final_state.get("total_tokens", 0),
            total_cost_usd=final_state.get("total_cost_usd", 0.0),
            execution_time_ms=execution_time_ms,
            completed_at=datetime.now(UTC),
            summary=job_summary,
        )
        await self.uow.commit()

        return ClassificationSummaryResponse(
            challenge_id=challenge_id,
            primary_category=primary_cat,
            confidence_score=conf_score,
            recommended_specialist=final_state.get("recommended_specialist", "SpecialistAgent"),
            latest_job_id=ai_job.id,
            reasoning_summary=reasoning_sum,
            solution_strategy=final_state.get("solution_strategy", {}),
            execution_time_ms=execution_time_ms,
            total_tokens=final_state.get("total_tokens", 0),
            total_cost_usd=final_state.get("total_cost_usd", 0.0),
        )

    async def list_jobs(self, challenge_id: int | None = None) -> list[AIJobResponse]:
        """Lists AI analysis jobs with optional filtering by challenge."""
        if challenge_id:
            jobs = await self.uow.ai_jobs.get_by_challenge_id(challenge_id)
        else:
            jobs = await self.uow.ai_jobs.list(limit=50)
        return [AIJobResponse.model_validate(j) for j in jobs]

    async def get_job(self, job_id: int) -> AIJobResponse:
        """Retrieves an AI job by its ID."""
        job = await self.uow.ai_jobs.get_by_id(job_id)
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"AI Job with ID {job_id} not found",
            )
        return AIJobResponse.model_validate(job)

    async def get_latest_decision(self, challenge_id: int) -> AIDecisionResponse:
        """Retrieves the latest classification decision for a challenge."""
        decision = await self.uow.ai_decisions.get_latest_by_challenge_id(challenge_id)
        if not decision:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No AI decisions found for challenge {challenge_id}",
            )
        return AIDecisionResponse.model_validate(decision)

    async def get_reasoning_trail(self, challenge_id: int) -> list[AIReasoningResponse]:
        """Retrieves all reasoning steps for the latest job of a challenge."""
        latest_job = await self.uow.ai_jobs.get_latest_for_challenge(challenge_id)
        if not latest_job:
            return []
        steps = await self.uow.ai_reasoning.get_by_job_id(latest_job.id)
        return [AIReasoningResponse.model_validate(s) for s in steps]

    @staticmethod
    def get_providers_info() -> list[ProviderInfoResponse]:
        """Returns catalog of supported LLM providers and active status."""
        return [
            ProviderInfoResponse(
                name="openai",
                default_model=settings.OPENAI_MODEL,
                available=bool(settings.OPENAI_API_KEY),
                is_local=False,
            ),
            ProviderInfoResponse(
                name="claude",
                default_model=settings.ANTHROPIC_MODEL,
                available=bool(settings.ANTHROPIC_API_KEY),
                is_local=False,
            ),
            ProviderInfoResponse(
                name="gemini",
                default_model=settings.GEMINI_MODEL,
                available=bool(settings.GEMINI_API_KEY),
                is_local=False,
            ),
            ProviderInfoResponse(
                name="deepseek",
                default_model=settings.DEEPSEEK_MODEL,
                available=bool(settings.DEEPSEEK_API_KEY),
                is_local=False,
            ),
            ProviderInfoResponse(
                name="ollama",
                default_model=settings.OLLAMA_MODEL,
                available=True,
                is_local=True,
            ),
            ProviderInfoResponse(
                name="mock",
                default_model="mock-model",
                available=True,
                is_local=True,
            ),
        ]
