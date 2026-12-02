"""
============================================
Collaborative Multi-Agent LangGraph Workflow (Phase 7)
============================================
Orchestrates 8 independent cybersecurity domain specialist agents,
confidence calibration, Judge Agent conflict resolution, and Planner roadmap generation.
============================================
"""

import asyncio
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents.specialists import (
    AgentContext,
    AgentRunTelemetry,
    ExpertAgentRegistry,
)
from app.agents.specialists.judge_expert import JudgeExpertAgent
from app.agents.specialists.planner_expert import PlannerExpertAgent
from app.ai.security.prompt_guard import PromptSecurityGuard


class MultiAgentReasoningState(TypedDict):
    """Shared state passed across the Phase 7 collaborative LangGraph pipeline."""

    challenge_id: int
    challenge_metadata: dict[str, Any]
    workspace_metadata: dict[str, Any]
    evidence: dict[str, Any]
    tool_results: list[dict[str, Any]]
    previous_decisions: list[dict[str, Any]]
    agent_memories: dict[str, list[dict[str, Any]]]

    # Filter which specialists to invoke (None = all 8)
    target_agents: list[str] | None
    provider_name: str | None
    model_name: str | None

    # Agent outputs & telemetry
    expert_telemetries: list[dict[str, Any]]
    confidence_assessments: list[dict[str, Any]]
    judge_decision: dict[str, Any]
    final_plan: dict[str, Any]

    # Aggregated metrics & errors
    total_tokens: int
    security_warnings: list[str]
    errors: list[str]


async def context_aggregator_node(state: MultiAgentReasoningState) -> dict[str, Any]:
    """Sanitizes incoming evidence, tool results, and metadata before agent dispatch."""
    raw_evidence = state.get("evidence", {})
    clean_evidence, ev_warnings = PromptSecurityGuard.sanitize_context_dict(raw_evidence)

    raw_challenge = state.get("challenge_metadata", {})
    clean_challenge, ch_warnings = PromptSecurityGuard.sanitize_context_dict(raw_challenge)

    warnings = list(state.get("security_warnings", [])) + ev_warnings + ch_warnings
    return {
        "evidence": clean_evidence,
        "challenge_metadata": clean_challenge,
        "security_warnings": warnings,
    }


async def specialist_orchestrator_node(state: MultiAgentReasoningState) -> dict[str, Any]:
    """
    Concurrently invokes all registered (or requested) independent specialist agents.
    Each specialist receives Evidence, Tool Results, Workspace Metadata,
    Challenge Metadata, Previous Decisions, and its own Memory.
    """
    from app.ai.factory import get_llm_provider

    llm = get_llm_provider(
        provider_name=state.get("provider_name"),
        model_name=state.get("model_name"),
    )

    requested = state.get("target_agents")
    agents = ExpertAgentRegistry.list_all()
    if requested:
        req_set = {name.lower() for name in requested}
        agents = [a for a in agents if a.name.lower() in req_set]

    memories = state.get("agent_memories", {})

    async def _run_single(agent) -> AgentRunTelemetry:
        ctx = AgentContext(
            challenge_id=state["challenge_id"],
            challenge_metadata=state.get("challenge_metadata", {}),
            workspace_metadata=state.get("workspace_metadata", {}),
            evidence=state.get("evidence", {}),
            tool_results=state.get("tool_results", []),
            previous_decisions=state.get("previous_decisions", []),
            agent_memory=memories.get(agent.name, []),
        )
        return await agent.analyze(ctx, llm=llm)

    telemetries = await asyncio.gather(*[_run_single(a) for a in agents])
    total_tokens = state.get("total_tokens", 0) + sum(t.tokens_used for t in telemetries)

    return {
        "expert_telemetries": [t.model_dump() for t in telemetries],
        "total_tokens": total_tokens,
    }


async def confidence_calibrator_node(state: MultiAgentReasoningState) -> dict[str, Any]:
    """Evaluates and calibrates confidence scores across all participating specialists."""
    telemetries = [AgentRunTelemetry.model_validate(t) for t in state.get("expert_telemetries", [])]
    assessments, _ = JudgeExpertAgent.calibrate_agents(telemetries)
    return {
        "confidence_assessments": assessments,
    }


async def collaborative_judge_node(state: MultiAgentReasoningState) -> dict[str, Any]:
    """Invokes the Judge Agent to compare reasoning, resolve conflicts, and select winner."""
    from app.ai.factory import get_llm_provider

    llm = get_llm_provider(
        provider_name=state.get("provider_name"),
        model_name=state.get("model_name"),
    )
    telemetries = [AgentRunTelemetry.model_validate(t) for t in state.get("expert_telemetries", [])]
    assessments, matrix = JudgeExpertAgent.calibrate_agents(telemetries)

    judge = JudgeExpertAgent()
    decision, tokens = await judge.adjudicate(telemetries, assessments, matrix, llm=llm)

    # Mark winning agent in confidence assessments
    for item in assessments:
        item["is_selected"] = item["agent_name"] == decision.selected_agent

    return {
        "confidence_assessments": assessments,
        "judge_decision": decision.model_dump(),
        "total_tokens": state.get("total_tokens", 0) + tokens,
    }


async def strategy_planner_node(state: MultiAgentReasoningState) -> dict[str, Any]:
    """Invokes the Planner Agent to produce an ordered, non-exploitative solving roadmap."""
    from app.agents.specialists.base_expert import CollaborativeJudgeOutput
    from app.ai.factory import get_llm_provider

    llm = get_llm_provider(
        provider_name=state.get("provider_name"),
        model_name=state.get("model_name"),
    )
    telemetries = [AgentRunTelemetry.model_validate(t) for t in state.get("expert_telemetries", [])]
    judge_decision = CollaborativeJudgeOutput.model_validate(state["judge_decision"])

    winning_tel = next(
        (t for t in telemetries if t.output.agent == judge_decision.selected_agent),
        telemetries[0] if telemetries else None,
    )

    ctx = AgentContext(
        challenge_id=state["challenge_id"],
        challenge_metadata=state.get("challenge_metadata", {}),
        workspace_metadata=state.get("workspace_metadata", {}),
        evidence=state.get("evidence", {}),
        tool_results=state.get("tool_results", []),
        previous_decisions=state.get("previous_decisions", []),
    )

    planner = PlannerExpertAgent()
    plan, tokens = await planner.create_plan(ctx, judge_decision, winning_tel, llm=llm)

    return {
        "final_plan": plan.model_dump(),
        "total_tokens": state.get("total_tokens", 0) + tokens,
    }


def build_multi_agent_reasoning_graph() -> Any:
    """
    Builds and compiles the Phase 7 collaborative LangGraph StateGraph.
    """
    workflow = StateGraph(MultiAgentReasoningState)

    workflow.add_node("context_aggregator", context_aggregator_node)
    workflow.add_node("specialist_orchestrator", specialist_orchestrator_node)
    workflow.add_node("confidence_calibrator", confidence_calibrator_node)
    workflow.add_node("collaborative_judge", collaborative_judge_node)
    workflow.add_node("strategy_planner", strategy_planner_node)

    workflow.add_edge(START, "context_aggregator")
    workflow.add_edge("context_aggregator", "specialist_orchestrator")
    workflow.add_edge("specialist_orchestrator", "confidence_calibrator")
    workflow.add_edge("confidence_calibrator", "collaborative_judge")
    workflow.add_edge("collaborative_judge", "strategy_planner")
    workflow.add_edge("strategy_planner", END)

    return workflow.compile()


multi_agent_reasoning_pipeline = build_multi_agent_reasoning_graph()
