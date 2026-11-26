"""
============================================
Store Result Node
============================================
Finalizes state and prepares aggregated summary of multi-agent execution.
============================================
"""

from typing import Any

from app.agents.state import ClassificationState


async def store_result_node(state: ClassificationState) -> dict[str, Any]:
    """
    Aggregates final summary metrics for persistence.
    """
    reasoning_step = {
        "step_name": "decision_storage",
        "agent_role": "Pipeline Finalizer",
        "reasoning_text": (
            f"Multi-Agent classification workflow completed. "
            f"Final Category: {state.get('primary_category')}, "
            f"Calibrated Confidence: {state.get('confidence_score', 0.0):.0%}, "
            f"Total Tokens: {state.get('total_tokens', 0)}."
        ),
        "confidence_score": 1.0,
        "supporting_evidence": {
            "total_tokens": state.get("total_tokens", 0),
            "total_cost_usd": state.get("total_cost_usd", 0.0),
        },
        "alternatives_considered": [],
    }

    reasoning_steps = list(state.get("reasoning_steps", [])) + [reasoning_step]

    return {
        "reasoning_steps": reasoning_steps,
    }
