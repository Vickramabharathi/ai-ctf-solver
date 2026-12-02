"""
============================================
Self-Correcting Reasoning API Schemas (Phase 8)
============================================
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SelfCorrectStartRequest(BaseModel):
    """Request payload to start a self-correcting reasoning loop."""

    target_file: str | None = Field(default=None, description="Workspace-relative file path")
    initial_tool: str | None = Field(default=None, description="Optional starting tool override")
    initial_arguments: list[str] = Field(default_factory=list)
    max_retries: int | None = Field(default=None, ge=0, le=10)
    per_tool_timeout: int | None = Field(default=None, ge=1, le=300)
    total_timeout_seconds: int | None = Field(default=None, ge=1, le=1800)
    require_human_approval: bool = Field(default=False)
    force_approval_tools: list[str] = Field(default_factory=list)
    provider: str | None = Field(default=None)
    model: str | None = Field(default=None)


class ApproveSessionRequest(BaseModel):
    user_confirmed_flag: str | None = Field(
        default=None,
        description="Optional operator-confirmed flag string",
    )


class StopSessionRequest(BaseModel):
    reason: str = Field(default="Stopped by operator.")


class ReasoningSessionSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    challenge_id: int
    status: str
    current_attempt: int
    max_retries: int
    per_tool_timeout_seconds: int
    total_timeout_seconds: int
    primary_domain: str
    final_confidence: float
    verified_flag: str | None = None
    stop_reason: str | None = None
    checkpoint_thread_id: str
    summary: dict[str, Any] = Field(default_factory=dict)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class ReasoningAttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    attempt_number: int
    strategy_id: int | None = None
    tool_name: str
    tool_args: list[str] = Field(default_factory=list)
    target_file: str | None = None
    execution_job_id: int | None = None
    status: str
    result_summary: str
    confidence_score: float
    duration_ms: int
    created_at: datetime


class FailureRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    attempt_id: int
    failure_category: str
    severity: str
    error_message: str
    root_cause: str
    evidence_snapshot: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class StrategyHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    attempt_number: int
    strategy_signature: str
    domain: str
    tool_name: str
    arguments: list[str] = Field(default_factory=list)
    target_file: str | None = None
    rationale: str
    expected_outcome: str
    evidence_relevance: float
    expected_success_prob: float
    execution_cost: float
    risk_level: str
    rank_score: float
    status: str


class ReflectionRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    attempt_id: int
    what_happened: str
    what_was_expected: str
    what_went_wrong: str
    why_it_failed: str
    incorrect_assumptions: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    recommended_changes: list[str] = Field(default_factory=list)
    confidence_delta: float


class RetryHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    attempt_number: int
    decision: str
    retry_count: int
    backoff_seconds: float
    reason: str


class SuccessVerificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    attempt_id: int | None = None
    verification_method: str
    is_verified: bool
    candidate_flag: str | None = None
    evidence_reference: str
    verification_details: dict[str, Any] = Field(default_factory=dict)


class ReasoningSessionDetailResponse(BaseModel):
    session: ReasoningSessionSummaryResponse
    attempts: list[ReasoningAttemptResponse] = Field(default_factory=list)
    failures: list[FailureRecordResponse] = Field(default_factory=list)
    strategies: list[StrategyHistoryResponse] = Field(default_factory=list)
    reflections: list[ReflectionRecordResponse] = Field(default_factory=list)
    retries: list[RetryHistoryResponse] = Field(default_factory=list)
    verifications: list[SuccessVerificationResponse] = Field(default_factory=list)
