"""
============================================
Autonomous Solver Modular Components (Phase 10)
============================================
Single-responsibility domain components that compose Phase 4 (static evidence),
Phase 6 (ExecutionService sandbox), Phase 8 (ResultEvaluator, FailureAnalyzer,
ReflectionAgent, StrategyOptimizer, RetryController, SuccessVerificationService),
and Phase 9 (RetrievalService, MemoryService, ReflectionService).
============================================
"""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from typing import Any

from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.reasoning.failure_analyzer import FailureAnalyzer
from app.reasoning.reflection_agent import ReflectionAgent
from app.reasoning.result_evaluator import ResultEvaluator
from app.reasoning.retry_controller import RetryController
from app.reasoning.schemas import (
    EvaluationReport,
    ExecutionObservation,
    FailureDiagnosis,
    ReflectionSummary,
    RetryDecision,
    StrategyCandidate,
    VerificationOutcome,
)
from app.reasoning.strategy_optimizer import StrategyOptimizer
from app.reasoning.success_verifier import SuccessVerificationService
from app.schemas.memory import MemoryStoreRequest, RAGQueryRequest
from app.schemas.tools import ToolExecuteRequest
from app.services.execution_service import ExecutionService
from app.services.memory_services import MemoryService, ReflectionService, RetrievalService
from app.solver.flag_detector import FlagDetector, FlagMatch
from app.solver.writeup_generator import WriteupDraft, WriteupGenerator

logger = logging.getLogger(__name__)


class SolutionPlanner:
    """
    Retrieves relevant RAG memories, inspects challenge metadata & Phase 4 artifacts,
    and constructs an ordered queue of approved Phase 6 tool strategies.
    """

    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self.uow = uow
        self.retrieval = RetrievalService(uow)

    async def build_initial_plan(
        self,
        challenge_id: int,
        title: str,
        description: str,
        category: str,
        difficulty: str,
        target_file: str | None,
    ) -> dict[str, Any]:
        query_text = f"{category} {difficulty} CTF {title}: {description[:300]}"
        rag_resp = await self.retrieval.query_rag(
            RAGQueryRequest(
                query=query_text,
                category=category,
                difficulty=difficulty,
                top_k=5,
                max_context_tokens=1000,
                challenge_id=challenge_id,
            )
        )

        # Pull preferred tools from highest-ranked historical memories if available
        preferred_tools: list[str] = []
        for hit in rag_resp.results:
            for tool in hit.tools_used:
                if tool not in preferred_tools:
                    preferred_tools.append(tool)

        # Build baseline strategies from Phase 8 StrategyOptimizer domain chains
        candidates = StrategyOptimizer.generate_alternatives(
            domain=category or "Misc",
            target_file=target_file,
            tried_signatures=set(),
            failures=[],
            reflections=[],
            specialist_tools=preferred_tools,
        )

        return {
            "rag_context": rag_resp.context_text,
            "rag_hits_count": rag_resp.included_count,
            "strategies": [c.model_dump() for c in candidates],
        }


class SolverResultEvaluator:
    """Evaluates Phase 6 tool output and runs configurable FlagDetector scans."""

    @staticmethod
    def evaluate(
        strategy: StrategyCandidate,
        observation: ExecutionObservation,
        prior_confidence: float,
        custom_flag_patterns: list[str] | None = None,
    ) -> tuple[EvaluationReport, list[FlagMatch]]:
        report = ResultEvaluator.evaluate(
            strategy=strategy,
            observation=observation,
            prior_confidence=prior_confidence,
        )
        detector = FlagDetector(custom_patterns=custom_flag_patterns)
        sources: dict[str, str] = {}
        if observation.stdout:
            sources[f"{observation.tool_name}:stdout"] = observation.stdout
        parsed = observation.parsed_results or {}
        if parsed.get("flag_candidates"):
            sources[f"{observation.tool_name}:parsed"] = "\n".join(
                str(item) for item in parsed["flag_candidates"]
            )
        if parsed.get("interesting_strings"):
            sources[f"{observation.tool_name}:strings"] = "\n".join(
                str(item) for item in parsed["interesting_strings"]
            )
        matches = detector.scan_sources(sources)
        return report, matches


class AutonomousVerificationService:
    """
    Multi-method independent flag verifier.
    Supports:
    - CHALLENGE_VALIDATION (SHA-256 metadata check)
    - EXPECTED_FORMAT (FlagDetector regex strictly on tool output with exit_code == 0)
    - PLATFORM_RESPONSE (authorized platform API verification)
    - USER_CONFIRMATION (explicit operator approval)
    - INTERNAL_CONSISTENCY (consistent non-error sandbox execution + valid flag format)
    Never marks a challenge solved on unverified AI output alone.
    """

    @staticmethod
    def verify(
        observation: ExecutionObservation | None,
        flag_matches: list[FlagMatch],
        challenge_metadata: dict[str, Any] | None = None,
        custom_flag_patterns: list[str] | None = None,
        user_confirmed_flag: str | None = None,
        platform_response_verified: bool = False,
    ) -> VerificationOutcome:
        meta = dict(challenge_metadata or {})
        detector = FlagDetector(custom_patterns=custom_flag_patterns)

        # 1. User confirmation check
        if user_confirmed_flag:
            valid_fmt, matched_pat = detector.matches_expected_format(user_confirmed_flag)
            return VerificationOutcome(
                verification_method="USER_CONFIRMATION",
                is_verified=True,
                candidate_flag=user_confirmed_flag.strip(),
                evidence_reference="Confirmed directly by authorized operator.",
                verification_details={
                    "format_matched": valid_fmt,
                    "pattern_name": matched_pat or "user_supplied",
                },
            )

        if observation is None:
            return VerificationOutcome(
                verification_method="INTERNAL_CONSISTENCY",
                is_verified=False,
                candidate_flag=None,
                evidence_reference="No sandbox tool observation exists to verify.",
                verification_details={"reason": "missing_observation"},
            )

        # Inject detected custom matches into parsed_results before delegating to Phase 8 verifier
        enriched_obs = observation.model_copy(deep=True)
        existing_cands = list((enriched_obs.parsed_results or {}).get("flag_candidates", []))
        for match in flag_matches:
            if match.flag not in existing_cands:
                existing_cands.append(match.flag)
        if existing_cands:
            enriched_obs.parsed_results = {
                **(enriched_obs.parsed_results or {}),
                "flag_candidates": existing_cands,
            }

        # 2. Delegate SHA-256 Challenge Validation or base Flag Pattern to Phase 8 verifier
        base_outcome = SuccessVerificationService.verify(
            observation=enriched_obs,
            challenge_metadata=meta,
            user_confirmed_flag=None,
            lab_response_verified=platform_response_verified,
        )

        # 3. Map & strengthen verification methods explicitly required in Phase 10
        if base_outcome.verification_method == "CHALLENGE_VALIDATION":
            return base_outcome

        if platform_response_verified and base_outcome.candidate_flag:
            return VerificationOutcome(
                verification_method="PLATFORM_RESPONSE",
                is_verified=True,
                candidate_flag=base_outcome.candidate_flag,
                evidence_reference=(
                    f"Platform/lab endpoint verified flag from '{observation.tool_name}'."
                ),
                verification_details={"tool": observation.tool_name},
            )

        # 4. Expected format + internal consistency strictly on exit_code == 0 sandbox output
        if observation.exit_code == 0 and flag_matches:
            best = flag_matches[0]
            return VerificationOutcome(
                verification_method="EXPECTED_FORMAT",
                is_verified=True,
                candidate_flag=best.flag,
                evidence_reference=(
                    f"Pattern '{best.pattern_name}' matched verified output from "
                    f"'{best.source}' (exit_code=0)."
                ),
                verification_details={
                    "pattern_matched": best.pattern_name,
                    "confidence": best.confidence,
                    "source": best.source,
                },
            )

        # Fallback: do NOT mark solved from unverified assertions
        return VerificationOutcome(
            verification_method="INTERNAL_CONSISTENCY",
            is_verified=False,
            candidate_flag=flag_matches[0].flag if flag_matches else None,
            evidence_reference=(
                "No verified flag satisfied format + clean sandbox execution checks."
            ),
            verification_details={
                "exit_code": observation.exit_code,
                "matches_found": len(flag_matches),
            },
        )


class WorkflowManager:
    """Tracks timeline milestones, retry budget, and cooperative stop requests."""

    def __init__(self, max_retries: int | None = None) -> None:
        self.retry_controller = RetryController(max_retries=max_retries)

    @staticmethod
    def make_event(
        step_name: str,
        status: str,
        detail: str,
        duration_ms: int = 0,
    ) -> dict[str, Any]:
        return {
            "timestamp": datetime.now(UTC).isoformat(),
            "step": step_name,
            "status": status,
            "detail": detail,
            "duration_ms": duration_ms,
        }

    def check_retry(
        self,
        retry_count: int,
        elapsed_seconds: float,
        next_strategy: StrategyCandidate | None,
        tried_signatures: set[str],
        needs_more_evidence: bool = True,
    ) -> RetryDecision:
        return self.retry_controller.evaluate_next_step(
            current_retry_count=retry_count,
            elapsed_seconds=elapsed_seconds,
            next_strategy=next_strategy,
            tried_signatures=tried_signatures,
            needs_more_evidence=needs_more_evidence,
            approved_by_human=False,
        )


class CompletionManager:
    """Computes session quality & performance metrics and constructs WriteupDrafts."""

    @staticmethod
    def build_metrics(
        is_solved: bool,
        total_duration_ms: int,
        retry_count: int,
        rag_memories_used: int,
        tool_execution_count: int,
        verification_verified: bool,
        evidence_count: int,
        has_reasoning_summary: bool,
    ) -> dict[str, Any]:
        exact_ver = (is_solved and verification_verified) or (
            not is_solved and not verification_verified
        )
        accuracy = 1.0 if exact_ver else 0.5
        completeness = 0.4
        if evidence_count > 0:
            completeness += 0.3
        if has_reasoning_summary:
            completeness += 0.3
        return {
            "solve_rate": 1.0 if is_solved else 0.0,
            "solving_time_ms": max(1, int(total_duration_ms)),
            "retry_count": retry_count,
            "memory_hits_used": rag_memories_used,
            "tool_execution_count": tool_execution_count,
            "verification_accuracy": round(accuracy, 3),
            "explanation_completeness": round(min(1.0, completeness), 3),
        }

    @staticmethod
    def build_writeup_draft(
        challenge_id: int,
        title: str,
        category: str,
        difficulty: str,
        is_solved: bool,
        verified_flag: str | None,
        evidence_collected: list[str],
        reasoning_summary: str,
        tool_executions: list[dict[str, Any]],
        confidence_score: float,
        stop_reason: str | None,
    ) -> dict[str, Any]:
        status_word = "Solved" if is_solved else f"Incomplete ({stop_reason or 'UNSOLVED'})"
        exec_summary = (
            f"Challenge '{title}' (#{challenge_id}, {category}/{difficulty}) completed with status "
            f"'{status_word}' and confidence {confidence_score:.2f} across "
            f"{len(tool_executions)} sandboxed tool run(s)."
        )
        results_summary = (
            f"Verified flag '{verified_flag}' recovered via sandboxed evidence."
            if is_solved and verified_flag
            else f"No verified flag confirmed. Termination reason: {stop_reason or 'Budget reached'}."
        )
        lessons = [
            f"Prioritize approved {category} static/sandbox tooling before deeper exploration.",
            "Validate every candidate flag independently against verified sandbox outputs.",
        ]
        recommendations = [
            "Review extracted evidence artifacts and verify pattern coverage for custom flags.",
            "Store successful strategy summaries into RAG memory without raw reasoning traces.",
        ]
        draft = WriteupDraft(
            challenge_id=challenge_id,
            title=f"{title} — Autonomous Solve Write-up",
            executive_summary=exec_summary,
            category=category,
            difficulty=difficulty,
            evidence_collected=evidence_collected,
            reasoning_summary=reasoning_summary,
            tool_executions=tool_executions,
            results_summary=results_summary,
            verified_flag=verified_flag,
            lessons_learned=lessons,
            recommendations=recommendations,
        )
        gen = WriteupGenerator()
        return {
            "title": draft.title,
            "executive_summary": draft.executive_summary,
            "category": draft.category,
            "difficulty": draft.difficulty,
            "evidence_collected": draft.evidence_collected,
            "reasoning_summary": draft.reasoning_summary,
            "tool_executions": draft.tool_executions,
            "results_summary": draft.results_summary,
            "verified_flag": draft.verified_flag,
            "lessons_learned": draft.lessons_learned,
            "recommendations": draft.recommendations,
            "markdown_content": gen.render_markdown(draft),
            "html_content": gen.render_html(draft),
            "pdf_base64": gen.render_pdf_base64(draft),
        }


class ChallengeSolver:
    """
    Bridges LangGraph solver steps with Phase 6 sandbox execution,
    Phase 8 failure/reflection diagnosis, and Phase 9 persistent memory updates.
    """

    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self.uow = uow
        self.exec_service = ExecutionService(uow)
        self.memory_service = MemoryService(uow)
        self.reflection_service = ReflectionService(uow)

    async def execute_sandbox_strategy(
        self,
        challenge_id: int,
        strategy: StrategyCandidate,
    ) -> ExecutionObservation:
        t0 = time.perf_counter()
        req = ToolExecuteRequest(
            challenge_id=challenge_id,
            tool_name=strategy.tool_name,
            target_file=strategy.target_file,
            arguments=strategy.arguments,
        )
        try:
            result = await self.exec_service.execute_tool(
                request=req,
                initiated_by="AUTONOMOUS_SOLVER",
            )
            return ExecutionObservation(
                execution_job_id=result.id,
                tool_name=result.tool_name,
                status=result.status,
                exit_code=result.exit_code if result.exit_code is not None else 0,
                stdout=result.stdout or "",
                stderr=result.stderr or "",
                parsed_results=result.parsed_results or {},
                recommendations=result.recommendations or [],
                duration_ms=result.execution_time_ms or int((time.perf_counter() - t0) * 1000),
                timed_out=(result.status == "TIMED_OUT"),
            )
        except Exception as exc:
            logger.warning("Sandbox execution blocked/failed for %s: %s", strategy.tool_name, exc)
            return ExecutionObservation(
                tool_name=strategy.tool_name,
                status="BLOCKED",
                exit_code=1,
                stdout="",
                stderr=str(exc),
                parsed_results={},
                recommendations=["Verify target file or tool arguments against allowlist."],
                duration_ms=int((time.perf_counter() - t0) * 1000),
                timed_out=False,
            )

    @staticmethod
    async def diagnose_and_reflect(
        challenge_description: str,
        strategy: StrategyCandidate,
        observation: ExecutionObservation,
        evaluation: EvaluationReport,
        evidence_collected: list[str],
        prior_confidence: float,
    ) -> tuple[FailureDiagnosis, ReflectionSummary]:
        diagnosis = FailureAnalyzer.analyze(
            strategy=strategy,
            observation=observation,
            evaluation=evaluation,
        )
        reflection = await ReflectionAgent.reflect(
            challenge_description=challenge_description,
            strategy=strategy,
            observation=observation,
            diagnosis=diagnosis,
            supporting_evidence=evidence_collected[-5:],
            previous_confidence=prior_confidence,
        )
        return diagnosis, reflection

    async def persist_learning_memory(
        self,
        challenge_id: int,
        title: str,
        category: str,
        difficulty: str,
        is_solved: bool,
        reasoning_summary: str,
        tools_used: list[str],
        verified_flag: str | None,
    ) -> bool:
        try:
            if is_solved:
                await self.memory_service.store_memory(
                    MemoryStoreRequest(
                        memory_type="strategy_memory",
                        title=f"Solved {category} Strategy: {title}",
                        content_summary=(
                            f"Solved challenge #{challenge_id} ({category}/{difficulty}). "
                            f"Tools: {', '.join(tools_used) or 'none'}. "
                            f"Verified summary: {reasoning_summary[:400]}"
                        ),
                        category=category,
                        difficulty=difficulty,
                        tools_used=tools_used,
                        metadata={
                            "challenge_id": challenge_id,
                            "verified": bool(verified_flag),
                        },
                        importance_score=0.9,
                        confidence_score=0.92,
                        success_rate=1.0,
                        source_type="AUTONOMOUS_SOLVER",
                        source_id=challenge_id,
                    )
                )
            else:
                await self.reflection_service.store_reflection_memory(
                    title=f"Solver Reflection: {title}",
                    category=category,
                    failure_summary=f"Autonomous solver did not verify flag for challenge #{challenge_id}.",
                    lessons_learned=reasoning_summary[:400],
                    incorrect_assumptions=["Initial heuristic or tool chain lacked sufficient signal."],
                    improved_strategy="Combine static binary inspection with alternative domain tools.",
                    tools_used=tools_used,
                )
            return True
        except Exception as exc:
            logger.warning("Failed updating RAG memory after solve: %s", exc)
            return False
