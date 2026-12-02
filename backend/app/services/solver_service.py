"""
============================================
Phase 10 Solver Application Services
============================================
Clean Architecture application services orchestrating:
- ChallengeSolverService
- VerificationService
- WriteupService
- CompletionService
- SolutionHistoryService
============================================
"""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status

from app.core.config import settings
from app.database.models.solved_challenge import SolvedChallenge
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.schemas.solver import (
    AggregateSolverMetricsResponse,
    CompletionMetricResponse,
    SolutionStepResponse,
    SolverSessionResponse,
    SolverStartRequest,
    SolverTimelineResponse,
    SolverVerificationBundleResponse,
    VerificationRecordResponse,
    WriteupResponse,
)
from app.solver.langgraph_solver import build_autonomous_solver_graph

logger = logging.getLogger(__name__)


class SolutionHistoryService:
    """Queries timeline events and persistent SolutionHistory steps."""

    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self.uow = uow

    async def get_timeline(self, session_id: int) -> SolverTimelineResponse:
        session = await self.uow.solved_challenges.get_by_id(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Solver session {session_id} not found",
            )
        steps = await self.uow.solution_history.get_by_solved_id(session_id)
        return SolverTimelineResponse(
            session_id=session.id,
            challenge_id=session.challenge_id,
            status=session.status,
            timeline_events=list(session.timeline_events or []),
            solution_steps=[SolutionStepResponse.model_validate(s) for s in steps],
        )


class VerificationService:
    """Reads independent flag verification records for a solving session."""

    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self.uow = uow

    async def get_verification_bundle(self, session_id: int) -> SolverVerificationBundleResponse:
        session = await self.uow.solved_challenges.get_by_id(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Solver session {session_id} not found",
            )
        records = await self.uow.verification_history.get_by_solved_id(session_id)
        return SolverVerificationBundleResponse(
            session_id=session.id,
            challenge_id=session.challenge_id,
            is_solved=(session.status == "SOLVED" and bool(session.verified_flag)),
            verified_flag=session.verified_flag,
            verifications=[VerificationRecordResponse.model_validate(r) for r in records],
        )


class WriteupService:
    """Retrieves generated Write-ups with Markdown, HTML, and PDF exports."""

    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self.uow = uow

    async def get_writeup(self, session_id: int) -> WriteupResponse:
        session = await self.uow.solved_challenges.get_by_id(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Solver session {session_id} not found",
            )
        writeup = await self.uow.writeups.get_by_solved_id(session_id)
        if not writeup:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Write-up not yet generated for session {session_id}",
            )
        return WriteupResponse.model_validate(writeup)


class CompletionService:
    """Computes aggregated Phase 10 completion, verification, and memory-impact metrics."""

    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self.uow = uow

    async def get_aggregate_metrics(self) -> AggregateSolverMetricsResponse:
        sessions = await self.uow.solved_challenges.list(limit=500)
        metrics = await self.uow.completion_metrics.list(limit=500)
        writeups = await self.uow.writeups.list(limit=500)

        total = len(sessions)
        solved = [s for s in sessions if s.status == "SOLVED"]
        solved_count = len(solved)
        failed_or_stopped = total - solved_count

        solve_rate = round(solved_count / total, 4) if total else 0.0
        avg_time = (
            round(sum(s.total_duration_ms for s in sessions) / total, 2) if total else 0.0
        )
        avg_retries_success = (
            round(sum(s.retry_count for s in solved) / solved_count, 2)
            if solved_count
            else 0.0
        )

        mem_sessions = [s for s in sessions if (s.rag_memories_used or 0) > 0]
        mem_solved = [s for s in mem_sessions if s.status == "SOLVED"]
        mem_solve_rate = (
            round(len(mem_solved) / len(mem_sessions), 4) if mem_sessions else 0.0
        )

        ver_acc = (
            round(sum(m.verification_accuracy for m in metrics) / len(metrics), 4)
            if metrics
            else 1.0
        )
        exp_comp = (
            round(sum(m.explanation_completeness for m in metrics) / len(metrics), 4)
            if metrics
            else 1.0
        )

        return AggregateSolverMetricsResponse(
            total_sessions=total,
            solved_sessions=solved_count,
            failed_or_stopped_sessions=failed_or_stopped,
            overall_solve_rate=solve_rate,
            avg_solving_time_ms=avg_time,
            avg_retries_before_success=avg_retries_success,
            memory_assisted_solve_rate=mem_solve_rate,
            verification_accuracy=ver_acc,
            explanation_completeness=exp_comp,
            sessions_with_writeups=len(writeups),
        )


class ChallengeSolverService:
    """Coordinates autonomous end-to-end CTF challenge solving sessions."""

    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self.uow = uow

    async def _build_session_response(self, session: SolvedChallenge) -> SolverSessionResponse:
        steps = await self.uow.solution_history.get_by_solved_id(session.id)
        vers = await self.uow.verification_history.get_by_solved_id(session.id)
        metric = await self.uow.completion_metrics.get_by_solved_id(session.id)
        return SolverSessionResponse(
            id=session.id,
            challenge_id=session.challenge_id,
            status=session.status,
            category=session.category,
            difficulty=session.difficulty,
            verified_flag=session.verified_flag,
            confidence_score=session.confidence_score,
            retry_count=session.retry_count,
            tool_execution_count=session.tool_execution_count,
            total_duration_ms=session.total_duration_ms,
            rag_memories_used=session.rag_memories_used,
            memory_updated=session.memory_updated,
            stop_reason=session.stop_reason,
            timeline_events=list(session.timeline_events or []),
            summary=dict(session.summary or {}),
            started_at=session.started_at,
            completed_at=session.completed_at,
            created_at=session.created_at,
            solution_steps=[SolutionStepResponse.model_validate(s) for s in steps],
            verifications=[VerificationRecordResponse.model_validate(v) for v in vers],
            metric=CompletionMetricResponse.model_validate(metric) if metric else None,
        )

    async def start_autonomous_solve(
        self,
        challenge_id: int,
        request: SolverStartRequest | None = None,
        actor_user_id: int | None = None,
    ) -> SolverSessionResponse:
        req = request or SolverStartRequest()
        challenge = await self.uow.challenges.get_by_id(challenge_id)
        if not challenge:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Challenge {challenge_id} not found",
            )

        # Resolve workspace files & latest Phase 4 / Phase 5 hints safely
        files = await self.uow.challenge_files.get_by_challenge_id(challenge_id)
        default_target = (
            (files[0].storage_path or files[0].filename).replace("\\", "/") if files else None
        )
        target_file = req.target_file or default_target
        latest_analysis = await self.uow.analysis_jobs.get_latest_by_challenge(challenge_id)
        challenge_meta: dict[str, Any] = {}
        if latest_analysis and isinstance(latest_analysis.summary, dict):
            challenge_meta.update(latest_analysis.summary)

        cat_map = {
            "reverse": "Reverse Engineering",
            "re": "Reverse Engineering",
            "crypto": "Cryptography",
            "web": "Web Security",
            "forensics": "Forensics",
            "pwn": "Binary Exploitation",
            "stego": "Steganography",
            "osint": "OSINT",
            "misc": "Misc",
        }
        raw_cat = (challenge.expected_category or "Misc").strip()
        category = cat_map.get(raw_cat.lower(), raw_cat)
        difficulty = challenge.difficulty or "medium"

        now = datetime.now(UTC)
        session = await self.uow.solved_challenges.create(
            challenge_id=challenge_id,
            status="RUNNING",
            category=category,
            difficulty=difficulty,
            started_at=now,
            timeline_events=[],
            summary={},
        )
        await self.uow.audit_logs.create(
            user_id=actor_user_id,
            action="SOLVER_START",
            resource=f"solved_challenge:{session.id}",
            status="success",
            details={"challenge_id": challenge_id, "category": category},
        )
        await self.uow.commit()

        async def _is_stop_requested(sid: int) -> bool:
            row = await self.uow.solved_challenges.get_by_id(sid)
            return bool(row and row.status == "STOPPED")

        graph = build_autonomous_solver_graph(self.uow, stop_checker=_is_stop_requested)
        initial_state: dict[str, Any] = {
            "challenge_id": challenge_id,
            "solved_challenge_id": session.id,
            "challenge_title": challenge.title,
            "challenge_description": challenge.description or "",
            "category": category,
            "difficulty": difficulty,
            "target_file": target_file,
            "challenge_metadata": challenge_meta,
            "custom_flag_patterns": list(req.custom_flag_patterns or []),
            "user_confirmed_flag": req.user_confirmed_flag,
            "platform_response_verified": req.platform_response_verified,
            "max_retries": req.max_retries or settings.REASONING_MAX_RETRIES,
            "started_monotonic": time.monotonic(),
            "stop_requested": False,
            "tried_signatures": [],
            "tool_executions": [],
            "observations": [],
            "evidence_collected": [],
            "failures": [],
            "reflections": [],
            "verification_history": [],
            "solution_steps": [],
            "timeline_events": [],
            "retry_count": 0,
            "confidence_score": 0.5,
            "is_solved": False,
        }

        final_state = await graph.ainvoke(
            initial_state,
            config={"configurable": {"thread_id": f"solver-session-{session.id}"}},
        )

        # Persist steps, verifications, write-up, completion metrics, and summary
        for step in final_state.get("solution_steps", []):
            await self.uow.solution_history.create(
                solved_challenge_id=session.id,
                challenge_id=challenge_id,
                step_number=step["step_number"],
                phase_name=step["phase_name"],
                agent_name=step["agent_name"],
                tool_name=step.get("tool_name"),
                action_summary=step["action_summary"],
                outcome_status=step["outcome_status"],
                reasoning_excerpt=step.get("reasoning_excerpt", ""),
                duration_ms=step.get("duration_ms", 0),
            )

        for ver in final_state.get("verification_history", []):
            await self.uow.verification_history.create(
                solved_challenge_id=session.id,
                verification_method=ver["verification_method"],
                candidate_flag=ver.get("candidate_flag"),
                pattern_matched=ver.get("pattern_matched"),
                is_verified=bool(ver.get("is_verified", False)),
                evidence_reference=ver.get("evidence_reference", ""),
                details=ver.get("details", {}),
            )

        wp = final_state.get("writeup_payload")
        if wp:
            await self.uow.writeups.create(
                solved_challenge_id=session.id,
                challenge_id=challenge_id,
                title=wp["title"],
                executive_summary=wp["executive_summary"],
                category=wp["category"],
                difficulty=wp["difficulty"],
                evidence_collected=wp["evidence_collected"],
                reasoning_summary=wp["reasoning_summary"],
                tool_executions=wp["tool_executions"],
                results_summary=wp["results_summary"],
                verified_flag=wp.get("verified_flag"),
                lessons_learned=wp["lessons_learned"],
                recommendations=wp["recommendations"],
                markdown_content=wp["markdown_content"],
                html_content=wp["html_content"],
                pdf_base64=wp["pdf_base64"],
            )

        cm = final_state.get("completion_metrics") or {}
        if cm:
            await self.uow.completion_metrics.create(
                solved_challenge_id=session.id,
                challenge_id=challenge_id,
                solve_rate=float(cm.get("solve_rate", 0.0)),
                solving_time_ms=int(cm.get("solving_time_ms", 1)),
                retry_count=int(cm.get("retry_count", 0)),
                memory_hits_used=int(cm.get("memory_hits_used", 0)),
                tool_execution_count=int(cm.get("tool_execution_count", 0)),
                verification_accuracy=float(cm.get("verification_accuracy", 1.0)),
                explanation_completeness=float(cm.get("explanation_completeness", 1.0)),
            )

        total_ms = int(cm.get("solving_time_ms", 1))
        final_status = final_state.get("status", "FAILED")
        await self.uow.solved_challenges.update(
            session,
            status=final_status,
            verified_flag=final_state.get("verified_flag"),
            confidence_score=float(final_state.get("confidence_score", 0.0)),
            retry_count=int(final_state.get("retry_count", 0)),
            tool_execution_count=len(final_state.get("tool_executions", [])),
            total_duration_ms=total_ms,
            rag_memories_used=int(final_state.get("rag_hits_count", 0)),
            memory_updated=bool(final_state.get("memory_updated", False)),
            stop_reason=final_state.get("stop_reason"),
            timeline_events=list(final_state.get("timeline_events", [])),
            summary={
                "reasoning_summary": final_state.get("reasoning_summary", ""),
                "evidence_count": len(final_state.get("evidence_collected", [])),
                "tools_used": [t.get("tool_name") for t in final_state.get("tool_executions", [])],
            },
            completed_at=datetime.now(UTC),
        )
        await self.uow.audit_logs.create(
            user_id=actor_user_id,
            action="SOLVER_COMPLETE",
            resource=f"solved_challenge:{session.id}",
            status="success" if final_status == "SOLVED" else "warning",
            details={
                "challenge_id": challenge_id,
                "final_status": final_status,
                "verified": bool(final_state.get("verified_flag")),
            },
        )
        await self.uow.commit()
        refreshed = await self.uow.solved_challenges.get_by_id(session.id)
        return await self._build_session_response(refreshed or session)

    async def get_session(self, session_id: int) -> SolverSessionResponse:
        session = await self.uow.solved_challenges.get_by_id(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Solver session {session_id} not found",
            )
        return await self._build_session_response(session)

    async def stop_session(
        self,
        session_id: int,
        actor_user_id: int | None = None,
    ) -> SolverSessionResponse:
        session = await self.uow.solved_challenges.get_by_id(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Solver session {session_id} not found",
            )
        if session.status not in {"SOLVED", "FAILED", "RETRY_EXHAUSTED", "STOPPED"}:
            timeline = list(session.timeline_events or [])
            timeline.append(
                {
                    "timestamp": datetime.now(UTC).isoformat(),
                    "step": "Stop Request",
                    "status": "STOPPED",
                    "detail": "Execution stopped manually by authorized user.",
                    "duration_ms": 0,
                }
            )
            await self.uow.solved_challenges.update(
                session,
                status="STOPPED",
                stop_reason="Execution stopped manually by authorized user.",
                timeline_events=timeline,
                completed_at=datetime.now(UTC),
            )
            await self.uow.audit_logs.create(
                user_id=actor_user_id,
                action="SOLVER_STOP",
                resource=f"solved_challenge:{session.id}",
                status="success",
                details={"challenge_id": session.challenge_id},
            )
            await self.uow.commit()
        refreshed = await self.uow.solved_challenges.get_by_id(session_id)
        return await self._build_session_response(refreshed or session)
