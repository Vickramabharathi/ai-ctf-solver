"""
============================================
Collaborative Multi-Agent Reasoning Service (Phase 7)
============================================
Aggregates Challenge Metadata, Workspace Metadata, Static Analysis Evidence,
Phase 6 Tool Results, Phase 5 Decisions, and Agent Memory; executes the
collaborative LangGraph pipeline; persists full reasoning & planning history.
============================================
"""

import logging
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status

from app.agents.reasoning_graph import (
    MultiAgentReasoningState,
    build_multi_agent_reasoning_graph,
)
from app.agents.specialists import ExpertAgentRegistry
from app.ai.factory import get_llm_provider
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.memory.agent_memory import AgentMemoryStore
from app.schemas.reasoning import (
    AgentConfidenceResponse,
    AgentMemoryItemResponse,
    AgentReasoningEntryResponse,
    AgentSessionResponse,
    CollaborativeSessionDetailResponse,
    ExpertCatalogItemResponse,
    JudgeDecisionResponse,
    PlannerHistoryResponse,
)

logger = logging.getLogger(__name__)


class ReasoningService:
    """Service coordinating collaborative multi-agent cybersecurity reasoning."""

    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow
        self.memory_store = AgentMemoryStore(uow)

    async def run_collaborative_reasoning(
        self,
        challenge_id: int,
        target_agents: list[str] | None = None,
        provider_name: str | None = None,
        model_name: str | None = None,
    ) -> CollaborativeSessionDetailResponse:
        """
        Executes multi-agent collaborative reasoning across specialist experts,
        confidence calibration, Judge arbitration, and Strategy Planning.
        """
        start_time = time.time()

        # 1. Verify challenge exists
        challenge = await self.uow.challenges.get_by_id(challenge_id)
        if not challenge:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Challenge with ID {challenge_id} not found",
            )

        # 2. Gather Workspace & File metadata (Phase 3)
        workspace = await self.uow.workspaces.get_by_challenge_id(challenge_id)
        challenge_files = await self.uow.challenge_files.get_by_challenge_id(challenge_id)
        files_meta = [
            {
                "filename": cf.filename,
                "file_size": cf.file_size,
                "mime_type": cf.mime_type,
                "extension": Path(cf.filename).suffix.lstrip("."),
                "sha256": cf.sha256,
            }
            for cf in challenge_files
        ]
        workspace_metadata = {
            "workspace_id": workspace.id if workspace else None,
            "workspace_dir": workspace.workspace_dir if workspace else None,
            "file_count": len(files_meta),
            "files": files_meta,
        }

        # 3. Gather Static Analysis Evidence & IOCs (Phase 4)
        latest_analysis = await self.uow.analysis_jobs.get_latest_by_challenge(challenge_id)
        evidence_payload: dict[str, Any] = {}
        if latest_analysis:
            indicators = await self.uow.indicators.get_by_job_id(latest_analysis.id)
            ev_items = await self.uow.evidence.get_by_job_id(latest_analysis.id)
            evidence_payload = {
                "analysis_summary": latest_analysis.summary or {},
                "indicators": [
                    {
                        "type": i.indicator_type,
                        "value": i.indicator_value,
                        "severity": i.severity,
                    }
                    for i in indicators
                ],
                "evidence_items": [
                    {
                        "title": e.title,
                        "category": e.category,
                        "severity": e.severity,
                        "description": e.description,
                    }
                    for e in ev_items
                ],
            }

        # 4. Gather Previous AI Classification Decisions (Phase 5)
        prev_decisions: list[dict[str, Any]] = []
        latest_ai_decision = await self.uow.ai_decisions.get_latest_by_challenge_id(challenge_id)
        if latest_ai_decision:
            prev_decisions.append(
                {
                    "primary_category": latest_ai_decision.primary_category,
                    "confidence_score": latest_ai_decision.confidence_score,
                    "recommended_specialist": latest_ai_decision.recommended_specialist,
                    "reasoning_summary": latest_ai_decision.reasoning_summary,
                }
            )

        # 5. Gather Tool Execution Results (Phase 6)
        tool_jobs = await self.uow.execution_jobs.get_by_challenge_id(challenge_id)
        tool_results_payload: list[dict[str, Any]] = []
        for tj in tool_jobs[:10]:
            tr = await self.uow.tool_results.get_by_job_id(tj.id)
            if tr:
                tool_results_payload.append(
                    {
                        "tool": tr.tool_name,
                        "exit_code": tr.exit_code,
                        "parsed_results": tr.parsed_results,
                        "recommendations": tr.recommendations,
                    }
                )

        # 6. Load Agent Experiential Memory
        active_agent_names = target_agents or ExpertAgentRegistry.get_names()
        agent_memories: dict[str, list[dict[str, Any]]] = {}
        for agent_name in active_agent_names:
            agent_memories[agent_name] = await self.memory_store.load_agent_memory(agent_name, limit=3)

        # 7. Create AgentSession record
        provider = get_llm_provider(provider_name=provider_name, model_name=model_name)
        session = await self.uow.agent_sessions.create(
            challenge_id=challenge_id,
            status="RUNNING",
            provider=provider.provider_name,
            model=provider.model_name,
            active_agents=active_agent_names,
            started_at=datetime.now(UTC),
        )
        await self.uow.commit()

        # 8. Execute collaborative LangGraph workflow
        initial_state: MultiAgentReasoningState = {
            "challenge_id": challenge_id,
            "challenge_metadata": {
                "id": challenge.id,
                "title": challenge.title,
                "description": challenge.description or "",
                "difficulty": challenge.difficulty,
                "expected_category": challenge.expected_category or "",
                "tags": challenge.tags or [],
            },
            "workspace_metadata": workspace_metadata,
            "evidence": evidence_payload,
            "tool_results": tool_results_payload,
            "previous_decisions": prev_decisions,
            "agent_memories": agent_memories,
            "target_agents": target_agents,
            "provider_name": provider_name,
            "model_name": model_name,
            "expert_telemetries": [],
            "confidence_assessments": [],
            "judge_decision": {},
            "final_plan": {},
            "total_tokens": 0,
            "security_warnings": [],
            "errors": [],
        }

        graph = build_multi_agent_reasoning_graph()
        try:
            final_state = await graph.ainvoke(initial_state)
        except Exception as exc:
            logger.error(f"Collaborative reasoning graph failed: {exc}", exc_info=True)
            await self.uow.agent_sessions.update(
                session,
                status="FAILED",
                error_message=str(exc),
                completed_at=datetime.now(UTC),
            )
            await self.uow.commit()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Multi-agent reasoning pipeline failed: {exc}",
            ) from exc

        total_latency_ms = max(1, int((time.time() - start_time) * 1000))

        # 9. Persist Specialist AgentReasoning & AgentHistory memory
        persisted_reasonings = []
        for tel in final_state.get("expert_telemetries", []):
            out = tel["output"]
            rec = await self.uow.agent_reasoning.create(
                session_id=session.id,
                agent_name=out["agent"],
                domain=tel["domain"],
                confidence=float(out["confidence"]),
                reasoning=out["reasoning"],
                supporting_evidence=out.get("supporting_evidence", []),
                recommended_tools=out.get("recommended_tools", []),
                next_action=out.get("next_action", ""),
                warnings=out.get("warnings", []),
                estimated_success=float(out.get("estimated_success", 0.0)),
                latency_ms=int(tel.get("latency_ms", 0)),
                tokens_used=int(tel.get("tokens_used", 0)),
                raw_output=out,
            )
            persisted_reasonings.append(rec)

            # Save experiential memory
            await self.memory_store.save_agent_memory(
                session_id=session.id,
                challenge_id=challenge_id,
                agent_name=out["agent"],
                reasoning_summary=out["reasoning"][:500],
                confidence=float(out["confidence"]),
                successful_approaches=[out.get("next_action", "")] if out["confidence"] >= 0.6 else [],
                recommended_tools=out.get("recommended_tools", []),
                mistakes_noted=out.get("warnings", []),
            )

        # 10. Persist AgentConfidence calibration rows
        persisted_confidences = []
        for conf_item in final_state.get("confidence_assessments", []):
            c_rec = await self.uow.agent_confidence.create(
                session_id=session.id,
                agent_name=conf_item["agent_name"],
                raw_confidence=float(conf_item["raw_confidence"]),
                calibrated_confidence=float(conf_item["calibrated_confidence"]),
                evidence_weight=float(conf_item["evidence_weight"]),
                tool_support_weight=float(conf_item["tool_support_weight"]),
                is_selected=bool(conf_item["is_selected"]),
            )
            persisted_confidences.append(c_rec)

        # 11. Persist JudgeDecision
        jd = final_state.get("judge_decision", {})
        persisted_judge = await self.uow.judge_decisions.create(
            session_id=session.id,
            challenge_id=challenge_id,
            selected_agent=jd.get("selected_agent", "MiscAgent"),
            selected_domain=jd.get("selected_domain", "Misc"),
            final_confidence=float(jd.get("final_confidence", 0.5)),
            comparison_matrix=jd.get("comparison_matrix", []),
            conflict_resolution=jd.get("conflict_resolution", ""),
            rationale=jd.get("rationale", ""),
            alternative_agents=jd.get("alternative_agents", []),
        )

        # 12. Persist PlannerHistory
        fp = final_state.get("final_plan", {})
        persisted_plan = await self.uow.planner_history.create(
            session_id=session.id,
            challenge_id=challenge_id,
            steps=fp.get("steps", []),
            tool_order=fp.get("tool_order", []),
            execution_priority=fp.get("execution_priority", []),
            fallback_strategies=fp.get("fallback_strategies", []),
            estimated_time_minutes=int(fp.get("estimated_time_minutes", 15)),
            estimated_complexity=fp.get("estimated_complexity", "MEDIUM"),
            safety_boundary=fp.get("safety_boundary", "Analysis only."),
        )

        # 13. Finalize AgentSession
        await self.uow.agent_sessions.update(
            session,
            status="COMPLETED",
            primary_domain=persisted_judge.selected_domain,
            final_confidence=persisted_judge.final_confidence,
            total_tokens=int(final_state.get("total_tokens", 0)),
            total_latency_ms=total_latency_ms,
            completed_at=datetime.now(UTC),
            summary={
                "selected_agent": persisted_judge.selected_agent,
                "selected_domain": persisted_judge.selected_domain,
                "final_confidence": persisted_judge.final_confidence,
                "security_warnings": final_state.get("security_warnings", []),
                "agents_evaluated": len(persisted_reasonings),
            },
        )
        await self.uow.commit()

        return CollaborativeSessionDetailResponse(
            session=AgentSessionResponse.model_validate(session),
            agent_reasonings=[AgentReasoningEntryResponse.model_validate(r) for r in persisted_reasonings],
            confidence_assessments=[AgentConfidenceResponse.model_validate(c) for c in persisted_confidences],
            judge_decision=JudgeDecisionResponse.model_validate(persisted_judge),
            plan=PlannerHistoryResponse.model_validate(persisted_plan),
        )

    async def get_session_detail(self, session_id: int) -> CollaborativeSessionDetailResponse:
        """Retrieves complete collaborative session details."""
        session = await self.uow.agent_sessions.get_by_id(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"AgentSession {session_id} not found",
            )
        reasonings = await self.uow.agent_reasoning.get_by_session_id(session_id)
        confidences = await self.uow.agent_confidence.get_by_session_id(session_id)
        judge = await self.uow.judge_decisions.get_by_session_id(session_id)
        plan = await self.uow.planner_history.get_by_session_id(session_id)

        return CollaborativeSessionDetailResponse(
            session=AgentSessionResponse.model_validate(session),
            agent_reasonings=[AgentReasoningEntryResponse.model_validate(r) for r in reasonings],
            confidence_assessments=[AgentConfidenceResponse.model_validate(c) for c in confidences],
            judge_decision=JudgeDecisionResponse.model_validate(judge) if judge else None,
            plan=PlannerHistoryResponse.model_validate(plan) if plan else None,
        )

    async def get_latest_for_challenge(self, challenge_id: int) -> CollaborativeSessionDetailResponse:
        """Retrieves latest collaborative reasoning session for a challenge."""
        session = await self.uow.agent_sessions.get_latest_for_challenge(challenge_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No multi-agent reasoning sessions found for challenge {challenge_id}",
            )
        return await self.get_session_detail(session.id)

    async def list_sessions(self, challenge_id: int | None = None) -> list[AgentSessionResponse]:
        """Lists multi-agent reasoning sessions."""
        if challenge_id:
            sessions = await self.uow.agent_sessions.get_by_challenge_id(challenge_id)
        else:
            sessions = await self.uow.agent_sessions.list(limit=50)
        return [AgentSessionResponse.model_validate(s) for s in sessions]

    async def get_agent_memory(self, agent_name: str) -> list[AgentMemoryItemResponse]:
        """Retrieves stored experiential memory entries for a specialist agent."""
        records = await self.uow.agent_history.get_by_agent_name(agent_name, limit=25)
        return [AgentMemoryItemResponse.model_validate(r) for r in records]

    @staticmethod
    def list_expert_catalog() -> list[ExpertCatalogItemResponse]:
        """Returns catalog of all 8 registered cybersecurity expert agents."""
        return [ExpertCatalogItemResponse.model_validate(item) for item in ExpertAgentRegistry.get_catalog()]
