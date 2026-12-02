"""
============================================
Multi-Agent Collaborative Reasoning Schemas (Phase 7)
============================================
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class MultiAgentRunRequest(BaseModel):
    """Payload to start a collaborative multi-agent reasoning session."""

    agents: list[str] | None = Field(
        default=None,
        description="Optional subset of specialist agents (defaults to all 8 experts)",
    )
    provider: str | None = Field(default=None, description="Optional LLM provider override")
    model: str | None = Field(default=None, description="Optional model override")


class AgentReasoningEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    agent_name: str
    domain: str
    confidence: float
    reasoning: str
    supporting_evidence: list[str] = Field(default_factory=list)
    recommended_tools: list[str] = Field(default_factory=list)
    next_action: str
    warnings: list[str] = Field(default_factory=list)
    estimated_success: float
    latency_ms: int
    tokens_used: int
    created_at: datetime


class AgentConfidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    agent_name: str
    raw_confidence: float
    calibrated_confidence: float
    evidence_weight: float
    tool_support_weight: float
    is_selected: bool


class JudgeDecisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    challenge_id: int
    selected_agent: str
    selected_domain: str
    final_confidence: float
    comparison_matrix: list[dict[str, Any]] = Field(default_factory=list)
    conflict_resolution: str
    rationale: str
    alternative_agents: list[str] = Field(default_factory=list)
    created_at: datetime


class PlannerHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    challenge_id: int
    steps: list[dict[str, Any]] = Field(default_factory=list)
    tool_order: list[str] = Field(default_factory=list)
    execution_priority: list[str] = Field(default_factory=list)
    fallback_strategies: list[str] = Field(default_factory=list)
    estimated_time_minutes: int
    estimated_complexity: str
    safety_boundary: str
    created_at: datetime


class AgentSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    challenge_id: int
    status: str
    provider: str
    model: str
    active_agents: list[str] = Field(default_factory=list)
    primary_domain: str
    final_confidence: float
    total_tokens: int
    total_latency_ms: int
    summary: dict[str, Any] = Field(default_factory=dict)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class CollaborativeSessionDetailResponse(BaseModel):
    """Full collaborative decision tree, timeline, confidence graph, and plan."""

    session: AgentSessionResponse
    agent_reasonings: list[AgentReasoningEntryResponse]
    confidence_assessments: list[AgentConfidenceResponse]
    judge_decision: JudgeDecisionResponse | None = None
    plan: PlannerHistoryResponse | None = None


class ExpertCatalogItemResponse(BaseModel):
    name: str
    domain: str
    capabilities: list[str]
    toolkit: list[str]
    description: str


class AgentMemoryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    challenge_id: int
    agent_name: str
    reasoning_summary: str
    mistakes_noted: list[str] = Field(default_factory=list)
    confidence: float
    successful_approaches: list[str] = Field(default_factory=list)
    recommended_tools: list[str] = Field(default_factory=list)
    created_at: datetime
