"""
============================================
Self-Correcting Reasoning Contracts (Phase 8)
============================================
Single-responsibility Pydantic contracts shared across the
ResultEvaluator, FailureAnalyzer, ReflectionAgent, StrategyOptimizer,
RetryController, SuccessVerificationService, and LangGraph workflow.
============================================
"""

import hashlib
from typing import Any

from pydantic import BaseModel, Field


class StrategyCandidate(BaseModel):
    """Structured strategy proposal targeting an approved Phase 6 tool."""

    domain: str
    tool_name: str
    arguments: list[str] = Field(default_factory=list)
    target_file: str | None = None
    rationale: str
    expected_outcome: str
    evidence_relevance: float = Field(ge=0.0, le=1.0, default=0.7)
    expected_success_prob: float = Field(ge=0.0, le=1.0, default=0.7)
    execution_cost: float = Field(ge=0.0, le=1.0, default=0.2)
    risk_level: str = "LOW"
    rank_score: float = 0.0
    requires_human_approval: bool = False

    def signature(self) -> str:
        """Canonical deterministic hash for duplicate strategy detection."""
        normalized_args = ",".join(sorted(self.arguments))
        raw = f"{self.tool_name.lower()}|{normalized_args}|{self.target_file or ''}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


class ExecutionObservation(BaseModel):
    """Normalized execution snapshot returned from Phase 6 ExecutionService."""

    execution_job_id: int | None = None
    tool_name: str
    status: str  # SUCCESS, FAILED, TIMED_OUT, BLOCKED
    exit_code: int = 0
    stdout: str = ""
    stderr: str = ""
    parsed_results: dict[str, Any] = Field(default_factory=dict)
    recommendations: list[str] = Field(default_factory=list)
    duration_ms: int = 0
    timed_out: bool = False


class EvaluationReport(BaseModel):
    """Structured output of ResultEvaluator."""

    is_effective: bool
    evidence_gained: list[str] = Field(default_factory=list)
    confidence_score: float = Field(ge=0.0, le=1.0)
    needs_more_evidence: bool = False
    anomalies: list[str] = Field(default_factory=list)
    summary: str


class FailureDiagnosis(BaseModel):
    """Structured output of FailureAnalyzer."""

    failure_category: str
    severity: str = "MEDIUM"
    error_message: str
    root_cause: str
    evidence_snapshot: dict[str, Any] = Field(default_factory=dict)


class ReflectionSummary(BaseModel):
    """Concise, evidence-based reflection summary (no private chain-of-thought)."""

    what_happened: str
    what_was_expected: str
    what_went_wrong: str
    why_it_failed: str
    incorrect_assumptions: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    recommended_changes: list[str] = Field(default_factory=list)
    confidence_delta: float = 0.0


class RetryDecision(BaseModel):
    """Governance decision produced by RetryController."""

    decision: str  # RETRY, STOP_MAX_RETRIES, STOP_TIMEOUT, STOP_DUPLICATE, PAUSE_HUMAN_APPROVAL, REQUEST_MORE_EVIDENCE
    should_continue: bool
    retry_count: int
    backoff_seconds: float = 0.0
    reason: str


class VerificationOutcome(BaseModel):
    """Independent success verification output."""

    verification_method: str
    is_verified: bool
    candidate_flag: str | None = None
    evidence_reference: str = ""
    verification_details: dict[str, Any] = Field(default_factory=dict)
