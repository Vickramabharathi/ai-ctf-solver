"""
============================================
AI Engine Schemas
============================================
Pydantic v2 schemas for AI multi-agent classification, decisions,
reasoning logs, and provider statuses.
============================================
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AIClassifyRequest(BaseModel):
    """Payload to trigger an AI classification run."""

    provider: str | None = Field(
        default=None,
        description="LLM provider override (e.g. 'openai', 'claude', 'ollama', 'mock')",
    )
    model: str | None = Field(default=None, description="Model identifier override (e.g. 'gpt-4o', 'llama3')")


class AIJobResponse(BaseModel):
    """Execution status and resource telemetry of an AI analysis job."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    challenge_id: int
    status: str
    provider: str
    model: str
    total_tokens: int
    total_cost_usd: float
    execution_time_ms: int
    started_at: datetime | None = None
    completed_at: datetime | None = None
    summary: dict[str, Any] = Field(default_factory=dict)
    error_message: str | None = None
    created_at: datetime


class AIDecisionResponse(BaseModel):
    """Structured decision output from the multi-agent pipeline."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    challenge_id: int
    decision_type: str
    primary_category: str
    confidence_score: float
    reasoning_summary: str
    evidence_used: list[Any] = Field(default_factory=list)
    alternative_categories: list[Any] = Field(default_factory=list)
    recommended_specialist: str | None = None
    solution_strategy: dict[str, Any] = Field(default_factory=dict)
    risks_and_pitfalls: list[str] = Field(default_factory=list)
    created_at: datetime


class AIReasoningResponse(BaseModel):
    """Granular XAI step reasoning item."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    step_name: str
    agent_role: str
    reasoning_text: str
    confidence_score: float
    supporting_evidence: dict[str, Any] = Field(default_factory=dict)
    alternatives_considered: list[Any] = Field(default_factory=list)
    created_at: datetime


class ClassificationSummaryResponse(BaseModel):
    """High-level summary of the latest AI classification for a challenge."""

    challenge_id: int
    primary_category: str
    confidence_score: float
    recommended_specialist: str
    latest_job_id: int
    reasoning_summary: str
    solution_strategy: dict[str, Any] = Field(default_factory=dict)
    execution_time_ms: int
    total_tokens: int
    total_cost_usd: float


class ProviderInfoResponse(BaseModel):
    """Information on configured LLM providers."""

    name: str
    default_model: str
    available: bool
    is_local: bool
