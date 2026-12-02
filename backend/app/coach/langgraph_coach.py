"""
============================================
AI Coach & Personalized Learning LangGraph Workflow (Phase 11)
============================================
6-Node stateful LangGraph workflow:
  Learning Analysis -> Skill Assessment -> Recommendation Generator ->
  Explanation Generator -> Coach Response -> Progress Update
Uses Phase 9 RAG + Phase 10 Solver telemetry while enforcing zero CoT leak.
============================================
"""

from __future__ import annotations

import time
from typing import Any, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.coach.analytics_engine import (
    AdaptivePathGenerator,
    AnalyticsEngine,
    SkillEvaluator,
    normalize_skill_category,
)
from app.coach.explainability import ExplainabilityEngine
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.schemas.memory import RAGQueryRequest
from app.services.memory_services import RetrievalService


class CoachGraphState(TypedDict, total=False):
    user_id: int
    username: str
    challenge_id: int | None
    solved_challenge_id: int | None
    category: str
    challenge_title: str
    question: str
    difficulty_mode: str
    guidance_style: str

    started_monotonic: float

    # Gathered telemetry & RAG
    evidence_items: list[str]
    tool_outputs: list[dict[str, Any]]
    failure_notes: list[str]
    confidence_score: float
    rag_context: str
    rag_hits_used: int

    # Analytics & Skills
    analytics_snapshot: dict[str, Any]
    skill_assessments: list[dict[str, Any]]
    recommendations: list[dict[str, Any]]

    # XAI & Coach Reply
    explanation_payload: dict[str, Any]
    coach_response: str
    response_time_ms: int
    workflow_trace: list[str]


def build_coach_learning_graph(uow: AbstractUnitOfWork) -> Any:
    """Build and compile the 6-node LangGraph AI Coach & Learning Analytics pipeline."""
    retrieval = RetrievalService(uow)

    async def learning_analysis_node(state: CoachGraphState) -> dict[str, Any]:
        """Node 1: Inspect solver telemetry, failures, execution jobs, and RAG memories."""
        user_id = state["user_id"]
        challenge_id = state.get("challenge_id")
        solved_id = state.get("solved_challenge_id")
        question = state.get("question", "")
        category = normalize_skill_category(state.get("category"))
        challenge_title = state.get("challenge_title", "Active Challenge")

        evidence_items: list[str] = []
        tool_outputs: list[dict[str, Any]] = []
        failure_notes: list[str] = []
        confidence_score = float(state.get("confidence_score", 0.72))

        solved_sessions = await uow.solved_challenges.list(limit=200)
        history_entries = await uow.learning_history.get_by_user_id(user_id, limit=200)
        coaching_sessions = await uow.coaching_sessions.get_by_user_id(user_id, limit=200)

        target_sc = None
        if solved_id:
            target_sc = await uow.solved_challenges.get_by_id(solved_id)
        elif challenge_id:
            by_ch = await uow.solved_challenges.get_by_challenge_id(challenge_id)
            if by_ch:
                target_sc = by_ch[0]

        if target_sc:
            category = normalize_skill_category(target_sc.category)
            confidence_score = float(target_sc.confidence_score or confidence_score)
            steps = await uow.solution_history.get_by_solved_id(target_sc.id)
            vers = await uow.verification_history.get_by_solved_id(target_sc.id)
            writeup = await uow.writeups.get_by_solved_id(target_sc.id)
            for st in steps:
                tool_outputs.append(
                    {
                        "tool_name": st.tool_name or st.phase_name,
                        "status": st.outcome_status,
                        "exit_code": 0 if st.outcome_status in {"SUCCESS", "EFFECTIVE", "COMPLETED"} else 1,
                        "summary": st.action_summary,
                    }
                )
            for v in vers:
                if v.evidence_reference:
                    evidence_items.append(v.evidence_reference)
            if writeup:
                evidence_items.extend(list(writeup.evidence_collected or [])[:4])
            if target_sc.stop_reason:
                failure_notes.append(target_sc.stop_reason)

        if challenge_id:
            ch = await uow.challenges.get_by_id(challenge_id)
            if ch:
                challenge_title = ch.title
                if not state.get("category"):
                    category = normalize_skill_category(ch.expected_category)
            latest_analysis = await uow.analysis_jobs.get_latest_by_challenge(challenge_id)
            if latest_analysis:
                inds = await uow.indicators.get_by_job_id(latest_analysis.id)
                for ind in inds[:4]:
                    evidence_items.append(f"{ind.indicator_type}: {ind.indicator_value}")

        snapshot = AnalyticsEngine.compute_snapshot(
            solved_sessions=solved_sessions,
            history_entries=history_entries,
            coaching_sessions=coaching_sessions,
        )

        rag_resp = await retrieval.query_rag(
            RAGQueryRequest(
                query=f"{category} {challenge_title}: {question[:220]}",
                category=category,
                top_k=3,
                max_context_tokens=600,
                challenge_id=challenge_id,
            )
        )

        trace = list(state.get("workflow_trace", []))
        trace.append("Learning Analysis")
        return {
            "category": category,
            "challenge_title": challenge_title,
            "evidence_items": evidence_items,
            "tool_outputs": tool_outputs,
            "failure_notes": failure_notes,
            "confidence_score": confidence_score,
            "analytics_snapshot": snapshot,
            "rag_context": rag_resp.context_text,
            "rag_hits_used": rag_resp.included_count,
            "workflow_trace": trace,
        }

    async def skill_assessment_node(state: CoachGraphState) -> dict[str, Any]:
        """Node 2: Compute 8-category cybersecurity skill scores and proficiency tiers."""
        snapshot = state.get("analytics_snapshot") or {}
        assessments = SkillEvaluator.evaluate(snapshot.get("category_performance", {}))
        trace = list(state.get("workflow_trace", []))
        trace.append("Skill Assessment")
        return {
            "skill_assessments": assessments,
            "workflow_trace": trace,
        }

    async def recommendation_generator_node(state: CoachGraphState) -> dict[str, Any]:
        """Node 3: Generate adaptive learning path, next challenges, and cert suggestions."""
        snapshot = state.get("analytics_snapshot") or {}
        skills = state.get("skill_assessments") or []
        recs = AdaptivePathGenerator.generate(
            skills=skills,
            weak_areas=list(snapshot.get("weak_areas", [])),
            success_rate=float(snapshot.get("success_rate", 0.0)),
        )
        trace = list(state.get("workflow_trace", []))
        trace.append("Recommendation Generator")
        return {
            "recommendations": recs,
            "workflow_trace": trace,
        }

    async def explanation_generator_node(state: CoachGraphState) -> dict[str, Any]:
        """Node 4: Synthesize evidence-grounded XAI payload (zero chain-of-thought)."""
        xai = ExplainabilityEngine.build_xai_explanation(
            category=state.get("category", "Miscellaneous"),
            question=state.get("question", "Explain the current solving approach."),
            difficulty_mode=state.get("difficulty_mode", "beginner"),
            guidance_style=state.get("guidance_style", "interactive"),
            evidence_items=state.get("evidence_items", []),
            tool_outputs=state.get("tool_outputs", []),
            confidence_score=float(state.get("confidence_score", 0.72)),
            failure_notes=state.get("failure_notes", []),
            rag_context=state.get("rag_context", ""),
            challenge_title=state.get("challenge_title", "Active Challenge"),
        )
        trace = list(state.get("workflow_trace", []))
        trace.append("Explanation Generator")
        return {
            "explanation_payload": xai,
            "workflow_trace": trace,
        }

    async def coach_response_node(state: CoachGraphState) -> dict[str, Any]:
        """Node 5: Format adaptive coaching message tailored to skill level & style."""
        xai = state.get("explanation_payload") or {}
        reply = ExplainabilityEngine.render_coach_message(
            xai=xai,
            category=state.get("category", "Miscellaneous"),
            question=state.get("question", ""),
            difficulty_mode=state.get("difficulty_mode", "beginner"),
            guidance_style=state.get("guidance_style", "interactive"),
        )
        trace = list(state.get("workflow_trace", []))
        trace.append("Coach Response")
        return {
            "coach_response": reply,
            "workflow_trace": trace,
        }

    async def progress_update_node(state: CoachGraphState) -> dict[str, Any]:
        """Node 6: Finalize coaching telemetry and latency calculation."""
        started = float(state.get("started_monotonic", time.monotonic()))
        elapsed_ms = max(1, int((time.monotonic() - started) * 1000))
        trace = list(state.get("workflow_trace", []))
        trace.append("Progress Update")
        return {
            "response_time_ms": elapsed_ms,
            "workflow_trace": trace,
        }

    workflow = StateGraph(CoachGraphState)
    workflow.add_node("learning_analysis", learning_analysis_node)
    workflow.add_node("skill_assessment", skill_assessment_node)
    workflow.add_node("recommendation_generator", recommendation_generator_node)
    workflow.add_node("explanation_generator", explanation_generator_node)
    workflow.add_node("coach_response", coach_response_node)
    workflow.add_node("progress_update", progress_update_node)

    workflow.add_edge(START, "learning_analysis")
    workflow.add_edge("learning_analysis", "skill_assessment")
    workflow.add_edge("skill_assessment", "recommendation_generator")
    workflow.add_edge("recommendation_generator", "explanation_generator")
    workflow.add_edge("explanation_generator", "coach_response")
    workflow.add_edge("coach_response", "progress_update")
    workflow.add_edge("progress_update", END)

    return workflow.compile(checkpointer=MemorySaver())
