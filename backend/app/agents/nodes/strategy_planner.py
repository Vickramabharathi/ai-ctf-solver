"""
============================================
Strategy Planner Node
============================================
Generates structured, educational solution strategies, recommended tools,
and analytical milestones without generating exploits.
============================================
"""

from typing import Any

from app.agents.schemas import StrategyOutput
from app.agents.state import ClassificationState
from app.ai.accounting.cost_tracker import CostTracker
from app.ai.base import BaseLLM, LLMMessage
from app.ai.factory import get_llm_provider
from app.ai.prompts.prompt_manager import PromptManager


async def strategy_planner_node(
    state: ClassificationState,
    llm: BaseLLM | None = None,
) -> dict[str, Any]:
    """
    Executes the Strategy Planner Agent.
    """
    provider = llm or get_llm_provider()

    system_prompt = PromptManager.get_template("strategy_planner_system")
    user_prompt = PromptManager.format_strategy_user_prompt(
        category=state.get("primary_category", "Miscellaneous"),
        judge_verdict=state.get("judge_verdict", {}),
        evidence_summary=state.get("static_evidence", {}),
    )

    messages = [
        LLMMessage(role="system", content=system_prompt),
        LLMMessage(role="user", content=user_prompt),
    ]

    try:
        structured, raw_resp = await provider.generate_structured(
            messages,
            schema=StrategyOutput,
            temperature=0.2,
        )
    except Exception as exc:
        cat = state.get("primary_category", "Miscellaneous")
        fallback_output = StrategyOutput(
            category=cat,
            title=f"General Analytical Strategy for {cat}",
            phases=[],
            recommended_tools=["strings", "file"],
            pitfalls=["Strategy formulation fallback occurred"],
            safety_guidelines="Execute in isolated sandbox.",
        )
        return {
            "solution_strategy": fallback_output.model_dump(),
            "errors": list(state.get("errors", [])) + [str(exc)],
        }

    cost = CostTracker.calculate_cost(
        raw_resp.model,
        raw_resp.usage.prompt_tokens,
        raw_resp.usage.completion_tokens,
    )

    reasoning_step = {
        "step_name": "strategy_generation",
        "agent_role": "Strategy Planner Agent",
        "reasoning_text": (
            f"Constructed {len(structured.phases)}-phase educational strategy for {structured.category}. "
            f"Recommended tools: {', '.join(structured.recommended_tools)}."
        ),
        "confidence_score": 0.95,
        "supporting_evidence": {
            "phase_count": len(structured.phases),
            "tool_count": len(structured.recommended_tools),
            "pitfall_count": len(structured.pitfalls),
        },
        "alternatives_considered": [],
    }

    prompt_log = {
        "prompt_name": "strategy_planner_system",
        "prompt_version": PromptManager.get_version("strategy_planner_system"),
        "system_prompt": system_prompt,
        "user_prompt": user_prompt,
        "response_text": raw_resp.content,
        "tokens_used": raw_resp.usage.total_tokens,
        "model": raw_resp.model,
    }

    usage_log = {
        "provider": raw_resp.provider,
        "model": raw_resp.model,
        "prompt_tokens": raw_resp.usage.prompt_tokens,
        "completion_tokens": raw_resp.usage.completion_tokens,
        "total_tokens": raw_resp.usage.total_tokens,
        "cost_usd": cost,
        "latency_ms": raw_resp.latency_ms,
    }

    reasoning_steps = list(state.get("reasoning_steps", [])) + [reasoning_step]
    prompt_logs = list(state.get("prompt_logs", [])) + [prompt_log]
    usage_logs = list(state.get("usage_logs", [])) + [usage_log]

    return {
        "solution_strategy": structured.model_dump(),
        "reasoning_steps": reasoning_steps,
        "prompt_logs": prompt_logs,
        "usage_logs": usage_logs,
        "total_tokens": state.get("total_tokens", 0) + raw_resp.usage.total_tokens,
        "total_cost_usd": round(state.get("total_cost_usd", 0.0) + cost, 6),
    }
