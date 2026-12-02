"""
============================================
Failure Analyzer Component (Phase 8)
============================================
Single responsibility: classifies failed or inconclusive attempts into
structured failure categories with root cause and evidence snapshots.
============================================
"""

from app.reasoning.schemas import (
    EvaluationReport,
    ExecutionObservation,
    FailureDiagnosis,
    StrategyCandidate,
)

FAILURE_CATEGORIES = {
    "TOOL_EXECUTION_FAILURE",
    "INCORRECT_PARAMETERS",
    "MISSING_DEPENDENCY",
    "INVALID_ASSUMPTION",
    "EMPTY_RESULTS",
    "UNEXPECTED_OUTPUT",
    "TIMEOUT_ERROR",
    "LOW_CONFIDENCE",
    "CONFLICTING_EVIDENCE",
    "UNSUCCESSFUL_STRATEGY",
}


class FailureAnalyzer:
    """Classifies execution & verification failures into structured diagnostics."""

    @staticmethod
    def analyze(
        strategy: StrategyCandidate,
        observation: ExecutionObservation,
        evaluation: EvaluationReport,
        verification_reason: str = "",
    ) -> FailureDiagnosis:
        """Diagnoses why the attempt failed or failed independent verification."""
        stderr_lower = observation.stderr.lower()
        stdout_lower = observation.stdout.lower()

        if observation.timed_out or observation.status == "TIMED_OUT":
            return FailureDiagnosis(
                failure_category="TIMEOUT_ERROR",
                severity="HIGH",
                error_message=observation.stderr or "Tool execution timed out.",
                root_cause=(
                    f"Tool '{strategy.tool_name}' did not finish within timeout budget; "
                    "search space or file size may be excessive."
                ),
                evidence_snapshot={"duration_ms": observation.duration_ms, "args": strategy.arguments},
            )

        if any(k in stderr_lower for k in ("not found", "no module named", "command not found", "missing")):
            return FailureDiagnosis(
                failure_category="MISSING_DEPENDENCY",
                severity="HIGH",
                error_message=observation.stderr[:300],
                root_cause=f"Required binary or library for '{strategy.tool_name}' unavailable in sandbox.",
                evidence_snapshot={"tool": strategy.tool_name, "stderr": observation.stderr[:300]},
            )

        if any(k in stderr_lower for k in ("invalid option", "unrecognized arguments", "usage:", "bad parameter")):
            return FailureDiagnosis(
                failure_category="INCORRECT_PARAMETERS",
                severity="MEDIUM",
                error_message=observation.stderr[:300],
                root_cause=f"Arguments {strategy.arguments} rejected by '{strategy.tool_name}'.",
                evidence_snapshot={"arguments": strategy.arguments, "stderr": observation.stderr[:300]},
            )

        if observation.status == "BLOCKED":
            return FailureDiagnosis(
                failure_category="TOOL_EXECUTION_FAILURE",
                severity="HIGH",
                error_message=observation.stderr or "Blocked by security policy.",
                root_cause="Proposed strategy violated Phase 6 sandbox security validation.",
                evidence_snapshot={"tool": strategy.tool_name, "args": strategy.arguments},
            )

        if observation.exit_code != 0:
            return FailureDiagnosis(
                failure_category="TOOL_EXECUTION_FAILURE",
                severity="HIGH",
                error_message=observation.stderr[:300] or f"Exit code {observation.exit_code}",
                root_cause=f"Tool '{strategy.tool_name}' terminated abnormally with exit code {observation.exit_code}.",
                evidence_snapshot={"exit_code": observation.exit_code, "stderr": observation.stderr[:300]},
            )

        if "empty" in evaluation.summary.lower() or (not stdout_lower.strip() and not observation.parsed_results):
            return FailureDiagnosis(
                failure_category="EMPTY_RESULTS",
                severity="LOW",
                error_message="Tool execution produced empty output.",
                root_cause=f"'{strategy.tool_name}' found no matching patterns in '{strategy.target_file}'.",
                evidence_snapshot={"target_file": strategy.target_file},
            )

        if evaluation.confidence_score < 0.45:
            return FailureDiagnosis(
                failure_category="LOW_CONFIDENCE",
                severity="MEDIUM",
                error_message=f"Calibrated confidence dropped to {evaluation.confidence_score:.2f}.",
                root_cause="Evidence alignment is weak; current domain hypothesis may be incomplete.",
                evidence_snapshot={"confidence": evaluation.confidence_score, "anomalies": evaluation.anomalies},
            )

        if "conflict" in verification_reason.lower():
            return FailureDiagnosis(
                failure_category="CONFLICTING_EVIDENCE",
                severity="MEDIUM",
                error_message=verification_reason,
                root_cause="Multiple indicators contradict the current solving hypothesis.",
                evidence_snapshot={"verification_reason": verification_reason},
            )

        if evaluation.anomalies:
            return FailureDiagnosis(
                failure_category="UNSUCCESSFUL_STRATEGY",
                severity="LOW",
                error_message=verification_reason or evaluation.summary,
                root_cause=(
                    f"Tool '{strategy.tool_name}' completed but did not achieve independent success verification."
                ),
                evidence_snapshot={"anomalies": evaluation.anomalies, "verification_reason": verification_reason},
            )

        return FailureDiagnosis(
            failure_category="INVALID_ASSUMPTION",
            severity="MEDIUM",
            error_message=verification_reason or "Strategy did not yield verified flag.",
            root_cause=f"Hypothesis '{strategy.rationale}' was not confirmed by artifact output.",
            evidence_snapshot={"tool": strategy.tool_name, "parsed": observation.parsed_results},
        )
