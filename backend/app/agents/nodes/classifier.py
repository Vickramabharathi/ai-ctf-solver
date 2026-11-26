"""
============================================
Classifier Agent Node
============================================
Analyzes static intelligence evidence to hypothesize the challenge category,
generate XAI reasoning, and identify alternative possibilities.
============================================
"""

from typing import Any

from app.agents.schemas import ClassifierOutput
from app.agents.state import ClassificationState
from app.ai.accounting.cost_tracker import CostTracker
from app.ai.base import BaseLLM, LLMMessage
from app.ai.factory import get_llm_provider
from app.ai.prompts.prompt_manager import PromptManager


async def classifier_agent_node(
    state: ClassificationState,
    llm: BaseLLM | None = None,
) -> dict[str, Any]:
    """
    Executes the Triage Classifier Agent.
    """
    provider = llm or get_llm_provider()

    system_prompt = PromptManager.get_template("classifier_system")
    user_prompt = PromptManager.format_classifier_user_prompt(
        title=state.get("challenge_title", ""),
        description=state.get("challenge_description", ""),
        files_info=state.get("files", []),
        evidence_summary=state.get("static_evidence", {}),
        iocs=state.get("iocs", []),
    )

    messages = [
        LLMMessage(role="system", content=system_prompt),
        LLMMessage(role="user", content=user_prompt),
    ]

    try:
        structured, raw_resp = await provider.generate_structured(
            messages,
            schema=ClassifierOutput,
            temperature=0.1,
        )
    except Exception as exc:
        fallback_output = ClassifierOutput(
            category="Miscellaneous",
            confidence=0.5,
            reasoning=f"Automated classification fell back due to inference issue: {exc}",
            alternative_categories=[],
            key_evidence=[],
            identified_indicators=[],
            recommended_tools=["strings", "file"],
            risks=["Classifier inference error fallback"],
        )
        return {
            "classifier_hypothesis": fallback_output.model_dump(),
            "primary_category": "Miscellaneous",
            "errors": list(state.get("errors", [])) + [str(exc)],
        }

    cost = CostTracker.calculate_cost(
        raw_resp.model,
        raw_resp.usage.prompt_tokens,
        raw_resp.usage.completion_tokens,
    )

    reasoning_step = {
        "step_name": "triage_classification",
        "agent_role": "Triage Classifier Agent",
        "reasoning_text": structured.reasoning,
        "confidence_score": structured.confidence,
        "supporting_evidence": {
            "key_evidence": structured.key_evidence,
            "identified_indicators": structured.identified_indicators,
        },
        "alternatives_considered": [a.model_dump() for a in structured.alternative_categories],
    }

    prompt_log = {
        "prompt_name": "classifier_system",
        "prompt_version": PromptManager.get_version("classifier_system"),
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
        "classifier_hypothesis": structured.model_dump(),
        "primary_category": structured.category,
        "reasoning_steps": reasoning_steps,
        "prompt_logs": prompt_logs,
        "usage_logs": usage_logs,
        "total_tokens": state.get("total_tokens", 0) + raw_resp.usage.total_tokens,
        "total_cost_usd": round(state.get("total_cost_usd", 0.0) + cost, 6),
    }
