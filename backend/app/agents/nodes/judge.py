"""
============================================
SOC Lead Judge Agent Node
============================================
Evaluates the classifier hypothesis, checks for conflicting or misleading evidence,
and issues an authoritative verdict: ACCEPT, ADJUST, or ESCALATE.
============================================
"""

from typing import Any

from app.agents.schemas import JudgeOutput
from app.agents.state import ClassificationState
from app.ai.accounting.cost_tracker import CostTracker
from app.ai.base import BaseLLM, LLMMessage
from app.ai.factory import get_llm_provider
from app.ai.prompts.prompt_manager import PromptManager


async def judge_agent_node(
    state: ClassificationState,
    llm: BaseLLM | None = None,
) -> dict[str, Any]:
    """
    Executes the SOC Lead Judge Agent.
    """
    provider = llm or get_llm_provider()

    system_prompt = PromptManager.get_template("judge_system")
    user_prompt = PromptManager.format_judge_user_prompt(
        classification_result=state.get("classifier_hypothesis", {}),
        evidence_summary=state.get("static_evidence", {}),
    )

    messages = [
        LLMMessage(role="system", content=system_prompt),
        LLMMessage(role="user", content=user_prompt),
    ]

    try:
        structured, raw_resp = await provider.generate_structured(
            messages,
            schema=JudgeOutput,
            temperature=0.1,
        )
    except Exception as exc:
        cat = state.get("primary_category", "Miscellaneous")
        fallback_output = JudgeOutput(
            verdict="ACCEPT",
            justification=f"Automated evaluation accepted default category due to: {exc}",
            confirmed_category=cat,
            confidence_score=state.get("confidence_score", 0.75),
            recommended_specialist=f"{cat.replace(' ', '')}Specialist",
            recommended_tools=["strings", "file"],
            evidence_coverage="Partial due to evaluation error fallback",
        )
        return {
            "judge_verdict": fallback_output.model_dump(),
            "primary_category": cat,
            "errors": list(state.get("errors", [])) + [str(exc)],
        }

    cost = CostTracker.calculate_cost(
        raw_resp.model,
        raw_resp.usage.prompt_tokens,
        raw_resp.usage.completion_tokens,
    )

    reasoning_step = {
        "step_name": "judge_review",
        "agent_role": "SOC Lead Judge Agent",
        "reasoning_text": (
            f"Verdict: {structured.verdict}. Justification: {structured.justification} "
            f"Confirmed Category: {structured.confirmed_category}."
        ),
        "confidence_score": structured.confidence_score,
        "supporting_evidence": {
            "verdict": structured.verdict,
            "evidence_coverage": structured.evidence_coverage,
            "recommended_tools": structured.recommended_tools,
        },
        "alternatives_considered": [],
    }

    prompt_log = {
        "prompt_name": "judge_system",
        "prompt_version": PromptManager.get_version("judge_system"),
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
        "judge_verdict": structured.model_dump(),
        "primary_category": structured.confirmed_category,
        "recommended_specialist": structured.recommended_specialist,
        "reasoning_steps": reasoning_steps,
        "prompt_logs": prompt_logs,
        "usage_logs": usage_logs,
        "total_tokens": state.get("total_tokens", 0) + raw_resp.usage.total_tokens,
        "total_cost_usd": round(state.get("total_cost_usd", 0.0) + cost, 6),
    }
