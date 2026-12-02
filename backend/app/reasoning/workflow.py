"""
============================================
Self-Correcting LangGraph Workflow (Phase 8)
============================================
Implements the 12-node stateful LangGraph workflow with checkpointer
persistence, conditional transitions, human approval checkpoints,
duplicate strategy prevention, and independent verification.
============================================
"""

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.agents.specialists import AgentContext, ExpertAgentRegistry
from app.agents.specialists.judge_expert import JudgeExpertAgent
from app.core.config import settings
from app.reasoning.failure_analyzer import FailureAnalyzer
from app.reasoning.human_approval import HumanApprovalHandler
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

ToolExecutorFn = Callable[[StrategyCandidate, int], Awaitable[ExecutionObservation]]


class SelfCorrectingState(TypedDict):
    """Stateful payload persisted via LangGraph checkpointer across attempts."""

    challenge_id: int
    challenge_metadata: dict[str, Any]
    workspace_metadata: dict[str, Any]
    evidence: dict[str, Any]
    target_file: str | None

    # Configuration & limits
    max_retries: int
    per_tool_timeout: int
    total_timeout_seconds: int
    force_approval_tools: list[str]
    require_human_approval_override: bool
    approved_by_human: bool
    stopped_by_user: bool
    user_confirmed_flag: str | None

    # Session runtime state
    started_monotonic: float
    primary_domain: str
    specialist_tools: list[str]
    current_attempt: int
    retry_count: int
    confidence_score: float

    # Strategy & Execution tracking
    candidate_queue: list[dict[str, Any]]
    current_strategy: dict[str, Any] | None
    tried_signatures: list[str]
    strategy_records: list[dict[str, Any]]

    last_observation: dict[str, Any] | None
    last_evaluation: dict[str, Any] | None
    last_diagnosis: dict[str, Any] | None
    last_verification: dict[str, Any] | None
    last_retry_decision: dict[str, Any] | None

    # Complete historical logs for DB persistence
    attempt_logs: list[dict[str, Any]]
    failure_logs: list[dict[str, Any]]
    reflection_logs: list[dict[str, Any]]
    retry_logs: list[dict[str, Any]]
    verification_logs: list[dict[str, Any]]

    # Terminal state
    final_status: str  # SUCCEEDED, WAITING_APPROVAL, STOPPED, RETRY_EXHAUSTED, TIMED_OUT, FAILED
    verified_flag: str | None
    stop_reason: str | None
    route_signal: str


# Shared checkpointer for resuming sessions across approvals/stops
REASONING_CHECKPOINTER = MemorySaver()


def build_self_correcting_graph(
    tool_executor: ToolExecutorFn,
    checkpointer: Any | None = None,
) -> Any:
    """
    Constructs and compiles the 12-node self-correcting LangGraph StateGraph.

    Nodes:
    1. load_challenge_state
    2. generate_strategy
    3. validate_strategy
    4. request_tool_execution
    5. evaluate_result
    6. verify_success
    7. analyze_failure
    8. reflect
    9. optimize_strategy
    10. check_retry_limit
    11. human_approval
    12. finish
    """

    # 1. Load Challenge State
    async def load_challenge_state(state: SelfCorrectingState) -> dict[str, Any]:
        started = state.get("started_monotonic") or time.monotonic()
        # Run Phase 7 specialist triage to identify primary domain & recommended tools
        domain = state.get("primary_domain") or ""
        specialist_tools = list(state.get("specialist_tools", []))
        conf = state.get("confidence_score", 0.5)

        if not domain or domain == "Misc":
            ctx = AgentContext(
                challenge_id=state["challenge_id"],
                challenge_metadata=state.get("challenge_metadata", {}),
                workspace_metadata=state.get("workspace_metadata", {}),
                evidence=state.get("evidence", {}),
            )
            experts = ExpertAgentRegistry.list_all()
            tels = await asyncio.gather(*[e.analyze(ctx) for e in experts])
            assessments, matrix = JudgeExpertAgent.calibrate_agents(tels)
            judge = JudgeExpertAgent()
            decision, _ = await judge.adjudicate(tels, assessments, matrix)
            domain = decision.selected_domain
            conf = decision.final_confidence
            winner = next((t for t in tels if t.output.agent == decision.selected_agent), None)
            if winner:
                specialist_tools = list(winner.output.recommended_tools)

        return {
            "started_monotonic": started,
            "primary_domain": domain or "Misc",
            "specialist_tools": specialist_tools,
            "confidence_score": conf,
        }

    # 2. Generate Strategy
    async def generate_strategy(state: SelfCorrectingState) -> dict[str, Any]:
        queue = list(state.get("candidate_queue", []))
        if queue:
            chosen = queue.pop(0)
            return {
                "current_strategy": chosen,
                "candidate_queue": queue,
                "route_signal": "VALIDATING",
            }

        tried = set(state.get("tried_signatures", []))
        failures = [FailureDiagnosis.model_validate(f) for f in state.get("failure_logs", [])]
        reflections = [
            ReflectionSummary.model_validate(r["reflection"])
            for r in state.get("reflection_logs", [])
        ]
        alternatives = StrategyOptimizer.generate_alternatives(
            domain=state.get("primary_domain", "Misc"),
            target_file=state.get("target_file"),
            tried_signatures=tried,
            failures=failures,
            reflections=reflections,
            require_approval_risks=settings.REASONING_REQUIRE_HUMAN_APPROVAL_RISK_LEVELS,
            specialist_tools=state.get("specialist_tools", []),
        )
        if not alternatives:
            return {
                "current_strategy": None,
                "candidate_queue": [],
                "final_status": "RETRY_EXHAUSTED",
                "stop_reason": "No further non-duplicate strategies available.",
                "route_signal": "NO_STRATEGY",
            }

        chosen_cand = alternatives[0]
        if state.get("require_human_approval_override"):
            chosen_cand.requires_human_approval = True

        remaining = [c.model_dump() for c in alternatives[1:]]
        return {
            "current_strategy": chosen_cand.model_dump(),
            "candidate_queue": remaining,
            "route_signal": "VALIDATING",
        }

    # 3. Validate Strategy
    async def validate_strategy(state: SelfCorrectingState) -> dict[str, Any]:
        if state.get("stopped_by_user"):
            return {
                "final_status": "STOPPED",
                "stop_reason": "Stopped by operator.",
                "route_signal": "FINISH",
            }

        raw_strat = state.get("current_strategy")
        if not raw_strat:
            return {
                "final_status": "RETRY_EXHAUSTED",
                "stop_reason": "No valid strategy candidate found.",
                "route_signal": "FINISH",
            }

        cand = StrategyCandidate.model_validate(raw_strat)
        sig = cand.signature()
        tried = set(state.get("tried_signatures", []))
        strategy_records = list(state.get("strategy_records", []))
        next_attempt_num = state.get("current_attempt", 0) + 1

        # Duplicate check
        if sig in tried:
            strategy_records.append(
                {
                    "attempt_number": next_attempt_num,
                    "strategy": cand.model_dump(),
                    "status": "REJECTED_DUPLICATE",
                }
            )
            return {
                "strategy_records": strategy_records,
                "route_signal": "DUPLICATE",
                "last_retry_decision": RetryDecision(
                    decision="STOP_DUPLICATE",
                    should_continue=False,
                    retry_count=state.get("retry_count", 0),
                    reason=f"Blocked duplicate strategy '{cand.tool_name}' ({sig[:8]}).",
                ).model_dump(),
            }

        # Check human approval gate
        needs_human = HumanApprovalHandler.requires_approval(
            strategy=cand,
            force_approval_tools=state.get("force_approval_tools", []),
            pre_approved=state.get("approved_by_human", False),
        )
        if needs_human:
            strategy_records.append(
                {
                    "attempt_number": next_attempt_num,
                    "strategy": cand.model_dump(),
                    "status": "PENDING_APPROVAL",
                }
            )
            return {
                "strategy_records": strategy_records,
                "route_signal": "NEEDS_APPROVAL",
            }

        strategy_records.append(
            {
                "attempt_number": next_attempt_num,
                "strategy": cand.model_dump(),
                "status": "VALIDATED",
            }
        )
        return {
            "strategy_records": strategy_records,
            "route_signal": "EXECUTE",
        }

    # 4. Request Tool Execution (strictly via Phase 6 callback)
    async def request_tool_execution(state: SelfCorrectingState) -> dict[str, Any]:
        cand = StrategyCandidate.model_validate(state["current_strategy"])
        attempt_num = state.get("current_attempt", 0) + 1
        tried = list(state.get("tried_signatures", []))
        tried.append(cand.signature())

        observation = await tool_executor(cand, state.get("per_tool_timeout", 60))

        return {
            "current_attempt": attempt_num,
            "tried_signatures": tried,
            "last_observation": observation.model_dump(),
            # Consume one-shot human approval once used
            "approved_by_human": False,
        }

    # 5. Evaluate Result
    async def evaluate_result(state: SelfCorrectingState) -> dict[str, Any]:
        cand = StrategyCandidate.model_validate(state["current_strategy"])
        obs = ExecutionObservation.model_validate(state["last_observation"])
        ev_report = ResultEvaluator.evaluate(
            strategy=cand,
            observation=obs,
            prior_confidence=state.get("confidence_score", 0.5),
        )
        return {
            "last_evaluation": ev_report.model_dump(),
            "confidence_score": ev_report.confidence_score,
        }

    # 6. Verify Success
    async def verify_success(state: SelfCorrectingState) -> dict[str, Any]:
        cand = StrategyCandidate.model_validate(state["current_strategy"])
        obs = ExecutionObservation.model_validate(state["last_observation"])
        ev_report = EvaluationReport.model_validate(state["last_evaluation"])
        attempt_num = state.get("current_attempt", 1)

        outcome = SuccessVerificationService.verify(
            observation=obs,
            challenge_metadata=state.get("challenge_metadata", {}),
            user_confirmed_flag=state.get("user_confirmed_flag"),
        )

        verification_logs = list(state.get("verification_logs", []))
        verification_logs.append(
            {"attempt_number": attempt_num, "outcome": outcome.model_dump()}
        )

        attempt_logs = list(state.get("attempt_logs", []))
        attempt_status = "SUCCEEDED" if outcome.is_verified else ("TIMED_OUT" if obs.timed_out else "FAILED")
        attempt_logs.append(
            {
                "attempt_number": attempt_num,
                "strategy": cand.model_dump(),
                "execution_job_id": obs.execution_job_id,
                "status": attempt_status,
                "result_summary": ev_report.summary,
                "confidence_score": ev_report.confidence_score,
                "duration_ms": obs.duration_ms,
            }
        )

        # Update last strategy status
        strategy_records = list(state.get("strategy_records", []))
        if strategy_records:
            strategy_records[-1]["status"] = "SUCCEEDED" if outcome.is_verified else "FAILED"

        if outcome.is_verified:
            return {
                "last_verification": outcome.model_dump(),
                "verification_logs": verification_logs,
                "attempt_logs": attempt_logs,
                "strategy_records": strategy_records,
                "final_status": "SUCCEEDED",
                "verified_flag": outcome.candidate_flag,
                "stop_reason": f"Independently verified via {outcome.verification_method}.",
                "route_signal": "SUCCEEDED",
            }

        return {
            "last_verification": outcome.model_dump(),
            "verification_logs": verification_logs,
            "attempt_logs": attempt_logs,
            "strategy_records": strategy_records,
            "route_signal": "FAILED",
        }

    # 7. Analyze Failure
    async def analyze_failure(state: SelfCorrectingState) -> dict[str, Any]:
        cand = StrategyCandidate.model_validate(state["current_strategy"])
        obs = ExecutionObservation.model_validate(state["last_observation"])
        ev_report = EvaluationReport.model_validate(state["last_evaluation"])
        verif = VerificationOutcome.model_validate(state["last_verification"])

        diagnosis = FailureAnalyzer.analyze(
            strategy=cand,
            observation=obs,
            evaluation=ev_report,
            verification_reason=verif.evidence_reference,
        )
        failure_logs = list(state.get("failure_logs", []))
        failure_logs.append(
            {
                "attempt_number": state.get("current_attempt", 1),
                **diagnosis.model_dump(),
            }
        )
        return {
            "last_diagnosis": diagnosis.model_dump(),
            "failure_logs": failure_logs,
        }

    # 8. Reflect
    async def reflect(state: SelfCorrectingState) -> dict[str, Any]:
        cand = StrategyCandidate.model_validate(state["current_strategy"])
        obs = ExecutionObservation.model_validate(state["last_observation"])
        diag = FailureDiagnosis.model_validate(state["last_diagnosis"])
        ev_report = EvaluationReport.model_validate(state["last_evaluation"])
        attempt_num = state.get("current_attempt", 1)

        reflection = await ReflectionAgent.reflect(
            challenge_description=state.get("challenge_metadata", {}).get("description", ""),
            strategy=cand,
            observation=obs,
            diagnosis=diag,
            supporting_evidence=ev_report.evidence_gained,
            previous_confidence=state.get("confidence_score", 0.5),
        )
        reflection_logs = list(state.get("reflection_logs", []))
        reflection_logs.append(
            {"attempt_number": attempt_num, "reflection": reflection.model_dump()}
        )
        return {
            "reflection_logs": reflection_logs,
        }

    # 9. Optimize Strategy
    async def optimize_strategy(state: SelfCorrectingState) -> dict[str, Any]:
        tried = set(state.get("tried_signatures", []))
        failures = [FailureDiagnosis.model_validate(f) for f in state.get("failure_logs", [])]
        reflections = [
            ReflectionSummary.model_validate(r["reflection"])
            for r in state.get("reflection_logs", [])
        ]
        alternatives = StrategyOptimizer.generate_alternatives(
            domain=state.get("primary_domain", "Misc"),
            target_file=state.get("target_file"),
            tried_signatures=tried,
            failures=failures,
            reflections=reflections,
            require_approval_risks=settings.REASONING_REQUIRE_HUMAN_APPROVAL_RISK_LEVELS,
            specialist_tools=state.get("specialist_tools", []),
        )
        return {
            "candidate_queue": [c.model_dump() for c in alternatives],
        }

    # 10. Check Retry Limit
    async def check_retry_limit(state: SelfCorrectingState) -> dict[str, Any]:
        controller = RetryController(
            max_retries=state.get("max_retries", settings.REASONING_MAX_RETRIES),
            per_tool_timeout=state.get("per_tool_timeout", settings.REASONING_PER_TOOL_TIMEOUT),
            total_timeout_seconds=state.get(
                "total_timeout_seconds", settings.REASONING_TOTAL_TIMEOUT_SECONDS
            ),
        )
        queue = list(state.get("candidate_queue", []))
        next_cand = StrategyCandidate.model_validate(queue[0]) if queue else None
        tried = set(state.get("tried_signatures", []))
        elapsed = time.monotonic() - state.get("started_monotonic", time.monotonic())
        needs_more = bool((state.get("last_evaluation") or {}).get("needs_more_evidence", False))

        decision = controller.evaluate_next_step(
            current_retry_count=state.get("retry_count", 0),
            elapsed_seconds=elapsed,
            next_strategy=next_cand,
            tried_signatures=tried,
            needs_more_evidence=needs_more,
            approved_by_human=state.get("approved_by_human", False),
        )

        retry_logs = list(state.get("retry_logs", []))
        retry_logs.append(
            {
                "attempt_number": state.get("current_attempt", 0),
                **decision.model_dump(),
            }
        )

        if decision.should_continue:
            # Respect configured small backoff delay (capped cleanly in tests)
            if decision.backoff_seconds > 0:
                await asyncio.sleep(min(decision.backoff_seconds, 0.05))
            return {
                "retry_count": decision.retry_count,
                "retry_logs": retry_logs,
                "last_retry_decision": decision.model_dump(),
                "route_signal": "RETRY",
            }

        status_map = {
            "STOP_MAX_RETRIES": "RETRY_EXHAUSTED",
            "STOP_TIMEOUT": "TIMED_OUT",
            "STOP_DUPLICATE": "RETRY_EXHAUSTED",
            "PAUSE_HUMAN_APPROVAL": "WAITING_APPROVAL",
        }
        next_status = status_map.get(decision.decision, "FAILED")
        next_route = "NEEDS_APPROVAL" if decision.decision == "PAUSE_HUMAN_APPROVAL" else "FINISH"

        return {
            "retry_logs": retry_logs,
            "last_retry_decision": decision.model_dump(),
            "final_status": next_status,
            "stop_reason": decision.reason,
            "route_signal": next_route,
        }

    # 11. Human Approval
    async def human_approval(state: SelfCorrectingState) -> dict[str, Any]:
        if state.get("approved_by_human"):
            return {
                "final_status": "RUNNING",
                "stop_reason": None,
                "route_signal": "EXECUTE",
            }
        cand = StrategyCandidate.model_validate(state["current_strategy"])
        return {
            "final_status": "WAITING_APPROVAL",
            "stop_reason": (
                f"Execution of tool '{cand.tool_name}' (risk={cand.risk_level}) "
                "requires human operator approval."
            ),
            "route_signal": "FINISH",
        }

    # 12. Finish
    async def finish(state: SelfCorrectingState) -> dict[str, Any]:
        return {
            "final_status": state.get("final_status", "COMPLETED"),
        }

    # Conditional routing helpers
    def _route_after_generate(state: SelfCorrectingState) -> str:
        return "finish" if state.get("route_signal") == "NO_STRATEGY" else "validate_strategy"

    def _route_after_validate(state: SelfCorrectingState) -> str:
        sig = state.get("route_signal")
        if sig == "EXECUTE":
            return "request_tool_execution"
        if sig == "NEEDS_APPROVAL":
            return "human_approval"
        if sig == "DUPLICATE":
            return "check_retry_limit"
        return "finish"

    def _route_after_verify(state: SelfCorrectingState) -> str:
        return "finish" if state.get("route_signal") == "SUCCEEDED" else "analyze_failure"

    def _route_after_retry_check(state: SelfCorrectingState) -> str:
        sig = state.get("route_signal")
        if sig == "RETRY":
            return "generate_strategy"
        if sig == "NEEDS_APPROVAL":
            return "human_approval"
        return "finish"

    def _route_after_human_approval(state: SelfCorrectingState) -> str:
        return "request_tool_execution" if state.get("route_signal") == "EXECUTE" else "finish"

    workflow = StateGraph(SelfCorrectingState)

    workflow.add_node("load_challenge_state", load_challenge_state)
    workflow.add_node("generate_strategy", generate_strategy)
    workflow.add_node("validate_strategy", validate_strategy)
    workflow.add_node("request_tool_execution", request_tool_execution)
    workflow.add_node("evaluate_result", evaluate_result)
    workflow.add_node("verify_success", verify_success)
    workflow.add_node("analyze_failure", analyze_failure)
    workflow.add_node("reflect", reflect)
    workflow.add_node("optimize_strategy", optimize_strategy)
    workflow.add_node("check_retry_limit", check_retry_limit)
    workflow.add_node("human_approval", human_approval)
    workflow.add_node("finish", finish)

    workflow.add_edge(START, "load_challenge_state")
    workflow.add_edge("load_challenge_state", "generate_strategy")
    workflow.add_conditional_edges(
        "generate_strategy",
        _route_after_generate,
        {"validate_strategy": "validate_strategy", "finish": "finish"},
    )
    workflow.add_conditional_edges(
        "validate_strategy",
        _route_after_validate,
        {
            "request_tool_execution": "request_tool_execution",
            "human_approval": "human_approval",
            "check_retry_limit": "check_retry_limit",
            "finish": "finish",
        },
    )
    workflow.add_edge("request_tool_execution", "evaluate_result")
    workflow.add_edge("evaluate_result", "verify_success")
    workflow.add_conditional_edges(
        "verify_success",
        _route_after_verify,
        {"finish": "finish", "analyze_failure": "analyze_failure"},
    )
    workflow.add_edge("analyze_failure", "reflect")
    workflow.add_edge("reflect", "optimize_strategy")
    workflow.add_edge("optimize_strategy", "check_retry_limit")
    workflow.add_conditional_edges(
        "check_retry_limit",
        _route_after_retry_check,
        {
            "generate_strategy": "generate_strategy",
            "human_approval": "human_approval",
            "finish": "finish",
        },
    )
    workflow.add_conditional_edges(
        "human_approval",
        _route_after_human_approval,
        {"request_tool_execution": "request_tool_execution", "finish": "finish"},
    )
    workflow.add_edge("finish", END)

    return workflow.compile(checkpointer=checkpointer or REASONING_CHECKPOINTER)
