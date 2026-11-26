"""
============================================
LangGraph Classification State Definition
============================================
Shared typed dictionary passed along the LangGraph multi-agent execution pipeline.
============================================
"""

from typing import Any, TypedDict


class ClassificationState(TypedDict):
    """Execution state passed through the LangGraph Multi-Agent pipeline."""

    challenge_id: int
    challenge_title: str
    challenge_description: str
    files: list[dict[str, Any]]
    static_evidence: dict[str, Any]
    iocs: list[dict[str, Any]]

    # Classifier output
    classifier_hypothesis: dict[str, Any]

    # Calibrated confidence
    confidence_score: float
    confidence_breakdown: dict[str, Any]

    # Judge evaluation
    judge_verdict: dict[str, Any]
    primary_category: str

    # Specialist routing & Strategy
    recommended_specialist: str
    solution_strategy: dict[str, Any]

    # XAI Reasoning & Audit logs
    reasoning_steps: list[dict[str, Any]]
    prompt_logs: list[dict[str, Any]]
    usage_logs: list[dict[str, Any]]

    total_tokens: int
    total_cost_usd: float
    errors: list[str]
    job_id: int | None
