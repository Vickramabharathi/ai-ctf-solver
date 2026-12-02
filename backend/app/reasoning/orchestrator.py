"""
============================================
Reasoning Orchestrator (Phase 8)
============================================
Coordinates Phase 3/4/6/7 context loading, Phase 6 ExecutionService bridge,
the 12-node LangGraph self-correcting loop with MemorySaver checkpointer,
human approval / stop lifecycle, and full persistence via ReasoningHistoryManager.
============================================
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status

from app.core.config import settings
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.reasoning.history_manager import ReasoningHistoryManager
from app.reasoning.schemas import ExecutionObservation, StrategyCandidate
from app.reasoning.workflow import (
    REASONING_CHECKPOINTER,
    SelfCorrectingState,
    build_self_correcting_graph,
)
from app.schemas.self_correction import (
    FailureRecordResponse,
    ReasoningAttemptResponse,
    ReasoningSessionDetailResponse,
    ReasoningSessionSummaryResponse,
    ReflectionRecordResponse,
    RetryHistoryResponse,
    SelfCorrectStartRequest,
    StrategyHistoryResponse,
    SuccessVerificationResponse,
)
from app.schemas.tools import ToolExecuteRequest
from app.services.execution_service import ExecutionService


class ReasoningOrchestrator:
    """High-level coordinator for self-correcting reasoning sessions."""

    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow
        self.history = ReasoningHistoryManager(uow)

    def _make_tool_executor(self, challenge_id: int):
        """Returns a callback bridging LangGraph strictly to Phase 6 ExecutionService."""
        exec_service = ExecutionService(self.uow)

        async def _execute(strategy: StrategyCandidate, timeout_sec: int) -> ExecutionObservation:
            try:
                res = await exec_service.execute_tool(
                    ToolExecuteRequest(
                        challenge_id=challenge_id,
                        tool_name=strategy.tool_name,
                        target_file=strategy.target_file,
                        arguments=strategy.arguments,
                        timeout_seconds=timeout_sec,
                    ),
                    initiated_by="SELF_CORRECTING_AGENT",
                )
                return ExecutionObservation(
                    execution_job_id=res.job_id,
                    tool_name=res.tool_name,
                    status=res.status,
                    exit_code=res.exit_code,
                    stdout=res.stdout,
                    stderr=res.stderr,
                    parsed_results=res.parsed_results,
                    recommendations=res.recommendations,
                    duration_ms=res.execution_time_ms,
                    timed_out=("timed out" in res.stderr.lower()),
                )
            except HTTPException as exc:
                return ExecutionObservation(
                    execution_job_id=None,
                    tool_name=strategy.tool_name,
                    status="BLOCKED",
                    exit_code=1,
                    stdout="",
                    stderr=str(exc.detail),
                    duration_ms=0,
                    timed_out=False,
                )

        return _execute

    async def start_session(
        self,
        challenge_id: int,
        request: SelfCorrectStartRequest,
    ) -> ReasoningSessionDetailResponse:
        """Starts an iterative self-correcting reasoning session."""
        challenge = await self.uow.challenges.get_by_id(challenge_id)
        if not challenge:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Challenge {challenge_id} not found",
            )

        workspace = await self.uow.workspaces.get_by_challenge_id(challenge_id)
        files = await self.uow.challenge_files.get_by_challenge_id(challenge_id)

        default_target = request.target_file
        if not default_target and files:
            default_target = f"uploads/{files[0].filename}"

        latest_analysis = await self.uow.analysis_jobs.get_latest_by_challenge(challenge_id)
        evidence_payload: dict[str, Any] = {}
        if latest_analysis:
            evidence_payload = {"summary": latest_analysis.summary or {}}

        thread_id = f"sc-{challenge_id}-{uuid.uuid4().hex[:10]}"
        max_retries = (
            request.max_retries
            if request.max_retries is not None
            else settings.REASONING_MAX_RETRIES
        )
        per_tool_timeout = (
            request.per_tool_timeout
            if request.per_tool_timeout is not None
            else settings.REASONING_PER_TOOL_TIMEOUT
        )
        total_timeout = (
            request.total_timeout_seconds
            if request.total_timeout_seconds is not None
            else settings.REASONING_TOTAL_TIMEOUT_SECONDS
        )

        session = await self.uow.reasoning_sessions.create(
            challenge_id=challenge_id,
            status="RUNNING",
            current_attempt=0,
            max_retries=max_retries,
            per_tool_timeout_seconds=per_tool_timeout,
            total_timeout_seconds=total_timeout,
            checkpoint_thread_id=thread_id,
            provider=request.provider or settings.DEFAULT_LLM_PROVIDER,
            model=request.model or "default",
            started_at=datetime.now(UTC),
        )
        await self.uow.commit()

        # Preload candidate queue if an explicit initial strategy is supplied
        candidate_queue = []
        if request.initial_tool:
            cand = StrategyCandidate(
                domain=challenge.expected_category or "Misc",
                tool_name=request.initial_tool,
                arguments=request.initial_arguments,
                target_file=default_target,
                rationale="Initial operator/planner tool strategy.",
                expected_outcome="Gather primary evidence or confirm vulnerability.",
                requires_human_approval=request.require_human_approval,
            )
            candidate_queue.append(cand.model_dump())

        initial_state: SelfCorrectingState = {
            "challenge_id": challenge_id,
            "challenge_metadata": {
                "id": challenge.id,
                "title": challenge.title,
                "description": challenge.description or "",
                "difficulty": challenge.difficulty,
                "expected_category": challenge.expected_category or "Misc",
            },
            "workspace_metadata": {
                "workspace_id": workspace.id if workspace else None,
                "files": [
                    {"filename": f.filename, "extension": f.filename.rsplit(".", 1)[-1] if "." in f.filename else ""}
                    for f in files
                ],
            },
            "evidence": evidence_payload,
            "target_file": default_target,
            "max_retries": max_retries,
            "per_tool_timeout": per_tool_timeout,
            "total_timeout_seconds": total_timeout,
            "force_approval_tools": request.force_approval_tools,
            "require_human_approval_override": request.require_human_approval,
            "approved_by_human": False,
            "stopped_by_user": False,
            "user_confirmed_flag": None,
            "started_monotonic": 0.0,
            "primary_domain": "Misc",
            "specialist_tools": [],
            "current_attempt": 0,
            "retry_count": 0,
            "confidence_score": 0.5,
            "candidate_queue": candidate_queue,
            "current_strategy": None,
            "tried_signatures": [],
            "strategy_records": [],
            "last_observation": None,
            "last_evaluation": None,
            "last_diagnosis": None,
            "last_verification": None,
            "last_retry_decision": None,
            "attempt_logs": [],
            "failure_logs": [],
            "reflection_logs": [],
            "retry_logs": [],
            "verification_logs": [],
            "final_status": "RUNNING",
            "verified_flag": None,
            "stop_reason": None,
            "route_signal": "START",
        }

        graph = build_self_correcting_graph(
            tool_executor=self._make_tool_executor(challenge_id),
            checkpointer=REASONING_CHECKPOINTER,
        )
        final_state = await graph.ainvoke(
            initial_state,
            config={"configurable": {"thread_id": thread_id}},
        )

        await self._persist_workflow_state(session, final_state)
        return await self.get_session_detail(session.id)

    async def approve_session(
        self,
        session_id: int,
        user_confirmed_flag: str | None = None,
    ) -> ReasoningSessionDetailResponse:
        """Approves a waiting strategy checkpoint and resumes the LangGraph workflow."""
        session = await self.uow.reasoning_sessions.get_by_id(session_id)
        if not session:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        if session.status != "WAITING_APPROVAL":
            raise HTTPException(
                status_code=400,
                detail=f"Session {session_id} is '{session.status}', not WAITING_APPROVAL",
            )

        graph = build_self_correcting_graph(
            tool_executor=self._make_tool_executor(session.challenge_id),
            checkpointer=REASONING_CHECKPOINTER,
        )
        config = {"configurable": {"thread_id": session.checkpoint_thread_id}}
        snapshot = graph.get_state(config)
        prev_values = dict(snapshot.values) if snapshot and snapshot.values else {}
        if not prev_values:
            raise HTTPException(status_code=400, detail="Checkpoint state not found for resume")

        # Update state with human approval and resume from validate/execution
        prev_values["approved_by_human"] = True
        prev_values["require_human_approval_override"] = False
        prev_values["force_approval_tools"] = []
        if prev_values.get("current_strategy"):
            prev_values["current_strategy"]["requires_human_approval"] = False
        if user_confirmed_flag:
            prev_values["user_confirmed_flag"] = user_confirmed_flag

        # Re-insert current_strategy at front of candidate_queue cleanly if needed
        cur_strat = prev_values.get("current_strategy")
        if cur_strat:
            prev_values["candidate_queue"] = [cur_strat] + list(prev_values.get("candidate_queue", []))
            prev_values["current_strategy"] = None

        final_state = await graph.ainvoke(prev_values, config=config)
        await self._persist_workflow_state(session, final_state)
        return await self.get_session_detail(session.id)

    async def stop_session(self, session_id: int, reason: str = "Stopped by user.") -> ReasoningSessionDetailResponse:
        """Stops a running or waiting reasoning session safely."""
        session = await self.uow.reasoning_sessions.get_by_id(session_id)
        if not session:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        await self.uow.reasoning_sessions.update(
            session,
            status="STOPPED",
            stop_reason=reason,
            completed_at=datetime.now(UTC),
        )
        await self.uow.commit()
        return await self.get_session_detail(session.id)

    async def _persist_workflow_state(self, session, final_state: dict[str, Any]) -> None:
        """Synchronizes LangGraph workflow logs into database repositories."""
        # Record only newly appended strategies/attempts by comparing counts
        existing_strats = await self.uow.strategy_history.get_by_session_id(session.id)
        for item in final_state.get("strategy_records", [])[len(existing_strats):]:
            cand = StrategyCandidate.model_validate(item["strategy"])
            await self.history.record_strategy(
                session_id=session.id,
                attempt_number=item["attempt_number"],
                strategy=cand,
                status=item["status"],
            )

        existing_attempts = await self.uow.reasoning_attempts.get_by_session_id(session.id)
        attempt_id_by_num: dict[int, int] = {a.attempt_number: a.id for a in existing_attempts}

        for att in final_state.get("attempt_logs", [])[len(existing_attempts):]:
            cand = StrategyCandidate.model_validate(att["strategy"])
            created_att = await self.history.record_attempt(
                session_id=session.id,
                attempt_number=att["attempt_number"],
                strategy_id=None,
                strategy=cand,
                execution_job_id=att.get("execution_job_id"),
                status=att["status"],
                result_summary=att["result_summary"],
                confidence_score=float(att["confidence_score"]),
                duration_ms=int(att["duration_ms"]),
            )
            attempt_id_by_num[att["attempt_number"]] = created_att.id

        existing_failures = await self.uow.failure_records.get_by_session_id(session.id)
        for fail in final_state.get("failure_logs", [])[len(existing_failures):]:
            att_id = attempt_id_by_num.get(fail["attempt_number"], next(iter(attempt_id_by_num.values()), 1))
            from app.reasoning.schemas import FailureDiagnosis

            await self.history.record_failure(
                session_id=session.id,
                attempt_id=att_id,
                diagnosis=FailureDiagnosis.model_validate(fail),
            )

        existing_refls = await self.uow.reflection_records.get_by_session_id(session.id)
        for ref in final_state.get("reflection_logs", [])[len(existing_refls):]:
            att_id = attempt_id_by_num.get(ref["attempt_number"], next(iter(attempt_id_by_num.values()), 1))
            from app.reasoning.schemas import ReflectionSummary

            await self.history.record_reflection(
                session_id=session.id,
                attempt_id=att_id,
                reflection=ReflectionSummary.model_validate(ref["reflection"]),
            )

        existing_retries = await self.uow.retry_history.get_by_session_id(session.id)
        for ret in final_state.get("retry_logs", [])[len(existing_retries):]:
            from app.reasoning.schemas import RetryDecision

            await self.history.record_retry(
                session_id=session.id,
                attempt_number=ret["attempt_number"],
                retry_decision=RetryDecision.model_validate(ret),
            )

        existing_verifs = await self.uow.success_verifications.get_by_session_id(session.id)
        for ver in final_state.get("verification_logs", [])[len(existing_verifs):]:
            att_id = attempt_id_by_num.get(ver["attempt_number"])
            from app.reasoning.schemas import VerificationOutcome

            await self.history.record_verification(
                session_id=session.id,
                attempt_id=att_id,
                outcome=VerificationOutcome.model_validate(ver["outcome"]),
            )

        final_status = final_state.get("final_status", "FAILED")
        await self.uow.reasoning_sessions.update(
            session,
            status=final_status,
            current_attempt=int(final_state.get("current_attempt", 0)),
            primary_domain=final_state.get("primary_domain", "Misc"),
            final_confidence=float(final_state.get("confidence_score", 0.0)),
            verified_flag=final_state.get("verified_flag"),
            stop_reason=final_state.get("stop_reason"),
            completed_at=datetime.now(UTC) if final_status != "WAITING_APPROVAL" else None,
            summary={
                "attempts": final_state.get("current_attempt", 0),
                "retries": final_state.get("retry_count", 0),
                "final_status": final_status,
                "verified_flag": final_state.get("verified_flag"),
                "stop_reason": final_state.get("stop_reason"),
            },
        )
        await self.uow.commit()

        # Phase 9: Persist verified experiences & reflections into self-learning vector memory
        if final_status == "SUCCEEDED":
            from app.schemas.memory import MemoryStoreRequest
            from app.services.memory_services import MemoryService

            mem_srv = MemoryService(self.uow)
            attempts_done = final_state.get("attempt_logs", [])
            last_tool = attempts_done[-1]["strategy"]["tool_name"] if attempts_done else "unknown"
            await mem_srv.store_memory(
                MemoryStoreRequest(
                    memory_type="challenge_memory",
                    title=f"Solved Challenge #{session.challenge_id} ({session.primary_domain})",
                    content_summary=(
                        f"Verified solution using {last_tool} across {session.current_attempt} attempt(s). "
                        f"Outcome: {final_state.get('stop_reason', 'Verified')}."
                    ),
                    category=session.primary_domain,
                    tools_used=[a["strategy"]["tool_name"] for a in attempts_done],
                    metadata={
                        "flag": final_state.get("verified_flag") or "",
                        "attempts": session.current_attempt,
                    },
                    importance_score=0.92,
                    confidence_score=session.final_confidence,
                    success_rate=1.0,
                    source_type="SELF_CORRECTION_SESSION",
                    source_id=session.id,
                )
            )
        elif final_state.get("reflection_logs"):
            from app.services.memory_services import ReflectionService

            ref_srv = ReflectionService(self.uow)
            last_ref = final_state["reflection_logs"][-1]["reflection"]
            await ref_srv.store_reflection_memory(
                title=f"Challenge #{session.challenge_id} Reflection",
                category=session.primary_domain,
                failure_summary=last_ref.get("what_went_wrong", "Execution failed"),
                lessons_learned=last_ref.get("why_it_failed", "Adjust strategy"),
                incorrect_assumptions=last_ref.get("incorrect_assumptions", []),
                improved_strategy="; ".join(last_ref.get("recommended_changes", ["Try fallback tool"])),
                tools_used=[
                    a["strategy"]["tool_name"] for a in final_state.get("attempt_logs", [])
                ],
            )

    async def get_session_detail(self, session_id: int) -> ReasoningSessionDetailResponse:
        session = await self.uow.reasoning_sessions.get_by_id(session_id)
        if not session:
            raise HTTPException(status_code=404, detail=f"ReasoningSession {session_id} not found")

        attempts = await self.uow.reasoning_attempts.get_by_session_id(session_id)
        failures = await self.uow.failure_records.get_by_session_id(session_id)
        strategies = await self.uow.strategy_history.get_by_session_id(session_id)
        reflections = await self.uow.reflection_records.get_by_session_id(session_id)
        retries = await self.uow.retry_history.get_by_session_id(session_id)
        verifs = await self.uow.success_verifications.get_by_session_id(session_id)

        return ReasoningSessionDetailResponse(
            session=ReasoningSessionSummaryResponse.model_validate(session),
            attempts=[ReasoningAttemptResponse.model_validate(a) for a in attempts],
            failures=[FailureRecordResponse.model_validate(f) for f in failures],
            strategies=[StrategyHistoryResponse.model_validate(s) for s in strategies],
            reflections=[ReflectionRecordResponse.model_validate(r) for r in reflections],
            retries=[RetryHistoryResponse.model_validate(rt) for rt in retries],
            verifications=[SuccessVerificationResponse.model_validate(v) for v in verifs],
        )

    async def get_attempts(self, session_id: int) -> list[ReasoningAttemptResponse]:
        items = await self.uow.reasoning_attempts.get_by_session_id(session_id)
        return [ReasoningAttemptResponse.model_validate(i) for i in items]

    async def get_failures(self, session_id: int) -> list[FailureRecordResponse]:
        items = await self.uow.failure_records.get_by_session_id(session_id)
        return [FailureRecordResponse.model_validate(i) for i in items]

    async def get_strategies(self, session_id: int) -> list[StrategyHistoryResponse]:
        items = await self.uow.strategy_history.get_by_session_id(session_id)
        return [StrategyHistoryResponse.model_validate(i) for i in items]
