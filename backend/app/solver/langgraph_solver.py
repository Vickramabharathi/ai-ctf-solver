"""
============================================
Autonomous CTF Solving LangGraph Workflow (Phase 10)
============================================
6-Node stateful LangGraph workflow:
  Solve Challenge -> Evaluate Results -> Verify Candidate Flag ->
  (retry -> Solve Challenge | verified/done -> Generate Write-up) ->
  Update Memory -> Finish
============================================
"""

from __future__ import annotations

import operator
import time
from typing import Annotated, Any, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.reasoning.schemas import (
    EvaluationReport,
    ExecutionObservation,
    FailureDiagnosis,
    ReflectionSummary,
    StrategyCandidate,
)
from app.reasoning.strategy_optimizer import StrategyOptimizer
from app.solver.orchestrator_components import (
    AutonomousVerificationService,
    ChallengeSolver,
    CompletionManager,
    SolutionPlanner,
    SolverResultEvaluator,
    WorkflowManager,
)


class SolverGraphState(TypedDict, total=False):
    challenge_id: int
    solved_challenge_id: int
    challenge_title: str
    challenge_description: str
    category: str
    difficulty: str
    target_file: str | None
    challenge_metadata: dict[str, Any]
    custom_flag_patterns: list[str]
    user_confirmed_flag: str | None
    platform_response_verified: bool

    max_retries: int
    started_monotonic: float
    stop_requested: bool

    # Planning & RAG
    plan_initialized: bool
    rag_context: str
    rag_hits_count: int
    planned_strategies: list[dict[str, Any]]
    current_strategy: dict[str, Any] | None
    tried_signatures: list[str]

    # Execution & Evaluation
    tool_executions: Annotated[list[dict[str, Any]], operator.add]
    observations: list[dict[str, Any]]
    latest_observation: dict[str, Any] | None
    latest_evaluation: dict[str, Any] | None
    latest_flag_matches: list[dict[str, Any]]
    evidence_collected: list[str]

    # Reflection & Verification
    failures: list[dict[str, Any]]
    reflections: list[dict[str, Any]]
    verification_outcome: dict[str, Any] | None
    verification_history: Annotated[list[dict[str, Any]], operator.add]
    solution_steps: Annotated[list[dict[str, Any]], operator.add]

    # Outcomes
    is_solved: bool
    verified_flag: str | None
    status: str
    stop_reason: str | None
    retry_count: int
    confidence_score: float
    reasoning_summary: str
    timeline_events: Annotated[list[dict[str, Any]], operator.add]
    writeup_payload: dict[str, Any] | None
    completion_metrics: dict[str, Any] | None
    memory_updated: bool
    next_route: str


def build_autonomous_solver_graph(
    uow: AbstractUnitOfWork,
    stop_checker: Any | None = None,
) -> Any:
    """Build and compile the 6-node LangGraph autonomous solving workflow."""
    planner = SolutionPlanner(uow)
    solver = ChallengeSolver(uow)

    async def solve_challenge_node(state: SolverGraphState) -> dict[str, Any]:
        """Node 1: Plan from RAG memory (once) & execute next approved Phase 6 tool."""
        t0 = time.perf_counter()
        events: list[dict[str, Any]] = []
        steps: list[dict[str, Any]] = []
        step_num = len(state.get("solution_steps", [])) + 1

        if stop_checker and await stop_checker(state["solved_challenge_id"]):
            return {
                "stop_requested": True,
                "status": "STOPPED",
                "latest_observation": None,
                "current_strategy": None,
                "stop_reason": "Stopped by operator request before tool execution.",
                "timeline_events": [
                    WorkflowManager.make_event(
                        "Solve Challenge", "STOPPED", "Operator stop request honored."
                    )
                ],
            }

        planned = list(state.get("planned_strategies", []))
        rag_context = state.get("rag_context", "")
        rag_hits = state.get("rag_hits_count", 0)
        plan_initialized = state.get("plan_initialized", False)

        if not plan_initialized:
            plan_bundle = await planner.build_initial_plan(
                challenge_id=state["challenge_id"],
                title=state.get("challenge_title", ""),
                description=state.get("challenge_description", ""),
                category=state.get("category", "Misc"),
                difficulty=state.get("difficulty", "medium"),
                target_file=state.get("target_file"),
            )
            rag_context = plan_bundle["rag_context"]
            rag_hits = plan_bundle["rag_hits_count"]
            planned = plan_bundle["strategies"]
            events.append(
                WorkflowManager.make_event(
                    "Solve Challenge",
                    "PLANNED",
                    f"Retrieved {rag_hits} RAG memory hits and queued {len(planned)} candidate strategies.",
                )
            )

        tried = set(state.get("tried_signatures", []))
        chosen_dict: dict[str, Any] | None = None
        remaining: list[dict[str, Any]] = []
        for idx, cand in enumerate(planned):
            sc = StrategyCandidate.model_validate(cand)
            if sc.signature() not in tried:
                chosen_dict = cand
                remaining = planned[idx + 1 :]
                break

        if chosen_dict is None:
            return {
                "plan_initialized": True,
                "rag_context": rag_context,
                "rag_hits_count": rag_hits,
                "planned_strategies": [],
                "current_strategy": None,
                "latest_observation": None,
                "timeline_events": events
                + [
                    WorkflowManager.make_event(
                        "Solve Challenge",
                        "NO_STRATEGY",
                        "No untried safe strategies remain.",
                    )
                ],
            }

        strategy = StrategyCandidate.model_validate(chosen_dict)
        tried.add(strategy.signature())
        obs = await solver.execute_sandbox_strategy(state["challenge_id"], strategy)
        dur = int((time.perf_counter() - t0) * 1000)

        tool_record = {
            "execution_job_id": obs.execution_job_id,
            "tool_name": obs.tool_name,
            "arguments": strategy.arguments,
            "target_file": strategy.target_file,
            "status": obs.status,
            "exit_code": obs.exit_code,
            "execution_time_ms": obs.duration_ms,
            "summary": f"Ran {obs.tool_name} ({obs.status}, exit={obs.exit_code}).",
        }
        steps.append(
            {
                "step_number": step_num,
                "phase_name": "Solve Challenge",
                "agent_name": "ChallengeSolver",
                "tool_name": obs.tool_name,
                "action_summary": f"Executed sandbox tool '{obs.tool_name}' ({strategy.rationale})",
                "outcome_status": obs.status,
                "reasoning_excerpt": strategy.rationale,
                "duration_ms": dur,
            }
        )
        events.append(
            WorkflowManager.make_event(
                "Solve Challenge",
                obs.status,
                f"Executed sandboxed '{obs.tool_name}' (exit={obs.exit_code}).",
                duration_ms=dur,
            )
        )

        return {
            "plan_initialized": True,
            "rag_context": rag_context,
            "rag_hits_count": rag_hits,
            "planned_strategies": remaining,
            "current_strategy": strategy.model_dump(),
            "tried_signatures": sorted(tried),
            "latest_observation": obs.model_dump(),
            "observations": list(state.get("observations", [])) + [obs.model_dump()],
            "tool_executions": [tool_record],
            "solution_steps": steps,
            "timeline_events": events,
        }

    async def evaluate_results_node(state: SolverGraphState) -> dict[str, Any]:
        """Node 2: Evaluate Phase 6 execution output & run FlagDetector."""
        t0 = time.perf_counter()
        obs_raw = state.get("latest_observation")
        strat_raw = state.get("current_strategy")
        prior_conf = float(state.get("confidence_score", 0.5))

        if not obs_raw or not strat_raw:
            return {
                "latest_evaluation": None,
                "latest_flag_matches": [],
                "timeline_events": [
                    WorkflowManager.make_event(
                        "Evaluate Results", "SKIPPED", "No tool output available to evaluate."
                    )
                ],
            }

        strategy = StrategyCandidate.model_validate(strat_raw)
        observation = ExecutionObservation.model_validate(obs_raw)
        report, matches = SolverResultEvaluator.evaluate(
            strategy=strategy,
            observation=observation,
            prior_confidence=prior_conf,
            custom_flag_patterns=state.get("custom_flag_patterns") or [],
        )

        evidence = list(state.get("evidence_collected", []))
        for item in report.evidence_gained:
            if item not in evidence:
                evidence.append(item)
        for m in matches:
            ev_line = f"Matched {m.pattern_name} pattern in {m.source}: {m.flag}"
            if ev_line not in evidence:
                evidence.append(ev_line)

        dur = int((time.perf_counter() - t0) * 1000)
        step_num = len(state.get("solution_steps", [])) + 1
        step_entry = {
            "step_number": step_num,
            "phase_name": "Evaluate Results",
            "agent_name": "ResultEvaluator",
            "tool_name": observation.tool_name,
            "action_summary": report.summary,
            "outcome_status": "EFFECTIVE" if report.is_effective else "INSUFFICIENT",
            "reasoning_excerpt": f"Confidence updated to {report.confidence_score:.2f}; matches={len(matches)}.",
            "duration_ms": dur,
        }
        return {
            "latest_evaluation": report.model_dump(),
            "latest_flag_matches": [
                {
                    "flag": m.flag,
                    "pattern_name": m.pattern_name,
                    "source": m.source,
                    "confidence": m.confidence,
                }
                for m in matches
            ],
            "evidence_collected": evidence,
            "confidence_score": report.confidence_score,
            "solution_steps": [step_entry],
            "timeline_events": [
                WorkflowManager.make_event(
                    "Evaluate Results",
                    "COMPLETED",
                    f"{report.summary} Found {len(matches)} flag match(es).",
                    duration_ms=dur,
                )
            ],
        }

    async def verify_candidate_flag_node(state: SolverGraphState) -> dict[str, Any]:
        """Node 3: Independently verify flag or trigger failure reflection + retry check."""
        t0 = time.perf_counter()
        if state.get("stop_requested"):
            return {
                "next_route": "generate_writeup",
                "status": "STOPPED",
                "is_solved": False,
            }

        obs_raw = state.get("latest_observation")
        observation = ExecutionObservation.model_validate(obs_raw) if obs_raw else None
        raw_matches = state.get("latest_flag_matches", [])
        from app.solver.flag_detector import FlagMatch

        matches = [
            FlagMatch(
                flag=m["flag"],
                pattern_name=m["pattern_name"],
                source=m["source"],
                confidence=m["confidence"],
            )
            for m in raw_matches
        ]

        outcome = AutonomousVerificationService.verify(
            observation=observation,
            flag_matches=matches,
            challenge_metadata=state.get("challenge_metadata") or {},
            custom_flag_patterns=state.get("custom_flag_patterns") or [],
            user_confirmed_flag=state.get("user_confirmed_flag"),
            platform_response_verified=bool(state.get("platform_response_verified", False)),
        )

        ver_record = {
            "verification_method": outcome.verification_method,
            "candidate_flag": outcome.candidate_flag,
            "pattern_matched": (outcome.verification_details or {}).get("pattern_matched"),
            "is_verified": outcome.is_verified,
            "evidence_reference": outcome.evidence_reference,
            "details": outcome.verification_details,
        }

        dur = int((time.perf_counter() - t0) * 1000)
        if outcome.is_verified:
            tool_name = observation.tool_name if observation else "validator"
            summary = (
                f"Solved '{state.get('challenge_title')}' using approved sandbox tool "
                f"'{tool_name}' verified via {outcome.verification_method}."
            )
            return {
                "verification_outcome": outcome.model_dump(),
                "verification_history": [ver_record],
                "is_solved": True,
                "verified_flag": outcome.candidate_flag,
                "status": "SOLVED",
                "stop_reason": None,
                "reasoning_summary": summary,
                "next_route": "generate_writeup",
                "timeline_events": [
                    WorkflowManager.make_event(
                        "Verify Candidate Flag",
                        "VERIFIED",
                        f"Verified flag via {outcome.verification_method}.",
                        duration_ms=dur,
                    )
                ],
            }

        # Not yet verified -> perform failure diagnosis & reflection, check retry controller
        retry_count = int(state.get("retry_count", 0))
        failures = list(state.get("failures", []))
        reflections = list(state.get("reflections", []))

        if observation and state.get("current_strategy") and state.get("latest_evaluation"):
            strategy = StrategyCandidate.model_validate(state["current_strategy"])
            evaluation = EvaluationReport.model_validate(state["latest_evaluation"])
            diag, refl = await solver.diagnose_and_reflect(
                challenge_description=state.get("challenge_description", ""),
                strategy=strategy,
                observation=observation,
                evaluation=evaluation,
                evidence_collected=state.get("evidence_collected", []),
                prior_confidence=float(state.get("confidence_score", 0.5)),
            )
            failures.append(diag.model_dump())
            reflections.append(refl.model_dump())

        # Regenerate / optimize next strategies using failures & reflections
        tried_sigs = set(state.get("tried_signatures", []))
        optimized = StrategyOptimizer.generate_alternatives(
            domain=state.get("category", "Misc"),
            target_file=state.get("target_file"),
            tried_signatures=tried_sigs,
            failures=[FailureDiagnosis.model_validate(f) for f in failures],
            reflections=[ReflectionSummary.model_validate(r) for r in reflections],
        )
        # Keep remaining valid planned candidates merged with newly ranked alternatives
        existing_planned = [
            StrategyCandidate.model_validate(s)
            for s in state.get("planned_strategies", [])
            if StrategyCandidate.model_validate(s).signature() not in tried_sigs
        ]
        seen_sigs = {c.signature() for c in existing_planned}
        for alt in optimized:
            if alt.signature() not in seen_sigs:
                existing_planned.append(alt)
                seen_sigs.add(alt.signature())

        next_cand = existing_planned[0] if existing_planned else None
        wf_mgr = WorkflowManager(max_retries=state.get("max_retries"))
        elapsed_s = max(0.0, time.monotonic() - float(state.get("started_monotonic", time.monotonic())))
        decision = wf_mgr.check_retry(
            retry_count=retry_count,
            elapsed_seconds=elapsed_s,
            next_strategy=next_cand,
            tried_signatures=tried_sigs,
            needs_more_evidence=True,
        )

        if decision.should_continue:
            return {
                "verification_outcome": outcome.model_dump(),
                "verification_history": [ver_record],
                "failures": failures,
                "reflections": reflections,
                "planned_strategies": [c.model_dump() for c in existing_planned],
                "retry_count": retry_count + 1,
                "next_route": "solve_challenge",
                "timeline_events": [
                    WorkflowManager.make_event(
                        "Verify Candidate Flag",
                        "RETRYING",
                        f"Unverified; scheduling retry #{retry_count + 1}: {decision.reason}",
                        duration_ms=dur,
                    )
                ],
            }

        final_status = (
            "RETRY_EXHAUSTED"
            if decision.decision in {"STOP_MAX_RETRIES", "STOP_DUPLICATE", "STOP_TIMEOUT"}
            else "FAILED"
        )
        summary = (
            f"Completed {retry_count} retry cycle(s) without verified flag. "
            f"Reason: {decision.reason}"
        )
        return {
            "verification_outcome": outcome.model_dump(),
            "verification_history": [ver_record],
            "failures": failures,
            "reflections": reflections,
            "is_solved": False,
            "verified_flag": None,
            "status": final_status,
            "stop_reason": decision.reason,
            "reasoning_summary": summary,
            "next_route": "generate_writeup",
            "timeline_events": [
                WorkflowManager.make_event(
                    "Verify Candidate Flag",
                    final_status,
                    decision.reason,
                    duration_ms=dur,
                )
            ],
        }

    def route_after_verification(state: SolverGraphState) -> str:
        return state.get("next_route", "generate_writeup")

    async def generate_writeup_node(state: SolverGraphState) -> dict[str, Any]:
        """Node 4: Generate structured write-up with Markdown, HTML, and PDF exports."""
        t0 = time.perf_counter()
        draft_payload = CompletionManager.build_writeup_draft(
            challenge_id=state["challenge_id"],
            title=state.get("challenge_title", f"Challenge {state['challenge_id']}"),
            category=state.get("category", "Misc"),
            difficulty=state.get("difficulty", "medium"),
            is_solved=bool(state.get("is_solved", False)),
            verified_flag=state.get("verified_flag"),
            evidence_collected=state.get("evidence_collected", []),
            reasoning_summary=state.get("reasoning_summary", "Executed bounded sandbox analysis."),
            tool_executions=state.get("tool_executions", []),
            confidence_score=float(state.get("confidence_score", 0.5)),
            stop_reason=state.get("stop_reason"),
        )
        dur = int((time.perf_counter() - t0) * 1000)
        return {
            "writeup_payload": draft_payload,
            "timeline_events": [
                WorkflowManager.make_event(
                    "Generate Write-up",
                    "COMPLETED",
                    "Generated structured write-up with Markdown, HTML, and PDF exports.",
                    duration_ms=dur,
                )
            ],
        }

    async def update_memory_node(state: SolverGraphState) -> dict[str, Any]:
        """Node 5: Persist concise verified summary or failure reflection into RAG memory."""
        t0 = time.perf_counter()
        tools_used = list(
            {
                t["tool_name"]
                for t in state.get("tool_executions", [])
                if t.get("tool_name")
            }
        )
        updated = await solver.persist_learning_memory(
            challenge_id=state["challenge_id"],
            title=state.get("challenge_title", f"Challenge {state['challenge_id']}"),
            category=state.get("category", "Misc"),
            difficulty=state.get("difficulty", "medium"),
            is_solved=bool(state.get("is_solved", False)),
            reasoning_summary=state.get("reasoning_summary", "Autonomous solver session."),
            tools_used=tools_used,
            verified_flag=state.get("verified_flag"),
        )
        dur = int((time.perf_counter() - t0) * 1000)
        return {
            "memory_updated": updated,
            "timeline_events": [
                WorkflowManager.make_event(
                    "Update Memory",
                    "COMPLETED" if updated else "SKIPPED",
                    "Updated persistent RAG memory collections." if updated else "Skipped memory persistence.",
                    duration_ms=dur,
                )
            ],
        }

    async def finish_node(state: SolverGraphState) -> dict[str, Any]:
        """Node 6: Finalize session and compute completion quality metrics."""
        total_ms = max(
            1,
            int((time.monotonic() - float(state.get("started_monotonic", time.monotonic()))) * 1000),
        )
        ver_outcome = state.get("verification_outcome") or {}
        metrics = CompletionManager.build_metrics(
            is_solved=bool(state.get("is_solved", False)),
            total_duration_ms=total_ms,
            retry_count=int(state.get("retry_count", 0)),
            rag_memories_used=int(state.get("rag_hits_count", 0)),
            tool_execution_count=len(state.get("tool_executions", [])),
            verification_verified=bool(ver_outcome.get("is_verified", False)),
            evidence_count=len(state.get("evidence_collected", [])),
            has_reasoning_summary=bool(state.get("reasoning_summary")),
        )
        return {
            "completion_metrics": metrics,
            "timeline_events": [
                WorkflowManager.make_event(
                    "Finish",
                    state.get("status", "COMPLETED"),
                    f"Session finished with status={state.get('status')} in {total_ms} ms.",
                )
            ],
        }

    workflow = StateGraph(SolverGraphState)
    workflow.add_node("solve_challenge", solve_challenge_node)
    workflow.add_node("evaluate_results", evaluate_results_node)
    workflow.add_node("verify_candidate_flag", verify_candidate_flag_node)
    workflow.add_node("generate_writeup", generate_writeup_node)
    workflow.add_node("update_memory", update_memory_node)
    workflow.add_node("finish", finish_node)

    workflow.add_edge(START, "solve_challenge")
    workflow.add_edge("solve_challenge", "evaluate_results")
    workflow.add_edge("evaluate_results", "verify_candidate_flag")
    workflow.add_conditional_edges(
        "verify_candidate_flag",
        route_after_verification,
        {
            "solve_challenge": "solve_challenge",
            "generate_writeup": "generate_writeup",
        },
    )
    workflow.add_edge("generate_writeup", "update_memory")
    workflow.add_edge("update_memory", "finish")
    workflow.add_edge("finish", END)

    return workflow.compile(checkpointer=MemorySaver())
