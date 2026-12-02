"""
============================================
Autonomous Solver Pydantic v2 Schemas (Phase 10)
============================================
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SolverStartRequest(BaseModel):
    custom_flag_patterns: list[str] = Field(
        default_factory=list,
        description="Optional custom regex patterns in addition to default CTF flag formats",
    )
    max_retries: int | None = Field(
        default=None,
        ge=1,
        le=15,
        description="Optional override for maximum bounded retry iterations",
    )
    target_file: str | None = Field(
        default=None,
        description="Optional primary filename in the challenge workspace",
    )
    user_confirmed_flag: str | None = Field(
        default=None,
        description="Optional explicit operator-confirmed flag for USER_CONFIRMATION verification",
    )
    platform_response_verified: bool = Field(
        default=False,
        description="True when authorized lab/CTF platform endpoint confirmed the submission",
    )


class TimelineEventResponse(BaseModel):
    timestamp: str
    step: str
    status: str
    detail: str
    duration_ms: int = 0


class SolutionStepResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    step_number: int
    phase_name: str
    agent_name: str
    tool_name: str | None = None
    action_summary: str
    outcome_status: str
    reasoning_excerpt: str
    duration_ms: int
    created_at: datetime


class VerificationRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    verification_method: str
    candidate_flag: str | None = None
    pattern_matched: str | None = None
    is_verified: bool
    evidence_reference: str
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class WriteupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solved_challenge_id: int
    challenge_id: int
    title: str
    executive_summary: str
    category: str
    difficulty: str
    evidence_collected: list[str] = Field(default_factory=list)
    reasoning_summary: str
    tool_executions: list[dict[str, Any]] = Field(default_factory=list)
    results_summary: str
    verified_flag: str | None = None
    lessons_learned: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    markdown_content: str
    html_content: str
    pdf_base64: str
    created_at: datetime


class CompletionMetricResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solved_challenge_id: int
    challenge_id: int
    solve_rate: float
    solving_time_ms: int
    retry_count: int
    memory_hits_used: int
    tool_execution_count: int
    verification_accuracy: float
    explanation_completeness: float
    created_at: datetime


class SolverSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    challenge_id: int
    status: str
    category: str
    difficulty: str
    verified_flag: str | None = None
    confidence_score: float
    retry_count: int
    tool_execution_count: int
    total_duration_ms: int
    rag_memories_used: int
    memory_updated: bool
    stop_reason: str | None = None
    timeline_events: list[dict[str, Any]] = Field(default_factory=list)
    summary: dict[str, Any] = Field(default_factory=dict)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
    solution_steps: list[SolutionStepResponse] = Field(default_factory=list)
    verifications: list[VerificationRecordResponse] = Field(default_factory=list)
    metric: CompletionMetricResponse | None = None


class SolverTimelineResponse(BaseModel):
    session_id: int
    challenge_id: int
    status: str
    timeline_events: list[dict[str, Any]]
    solution_steps: list[SolutionStepResponse]


class SolverVerificationBundleResponse(BaseModel):
    session_id: int
    challenge_id: int
    is_solved: bool
    verified_flag: str | None = None
    verifications: list[VerificationRecordResponse]


class AggregateSolverMetricsResponse(BaseModel):
    total_sessions: int
    solved_sessions: int
    failed_or_stopped_sessions: int
    overall_solve_rate: float
    avg_solving_time_ms: float
    avg_retries_before_success: float
    memory_assisted_solve_rate: float
    verification_accuracy: float
    explanation_completeness: float
    sessions_with_writeups: int
