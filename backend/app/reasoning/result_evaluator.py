"""
============================================
Result Evaluator Component (Phase 8)
============================================
Single responsibility: evaluates tool execution outputs, evidence gains,
timeouts, empty results, and confidence levels.
============================================
"""

from app.reasoning.schemas import (
    EvaluationReport,
    ExecutionObservation,
    StrategyCandidate,
)


class ResultEvaluator:
    """Evaluates whether a tool execution produced actionable intelligence."""

    @staticmethod
    def evaluate(
        strategy: StrategyCandidate,
        observation: ExecutionObservation,
        prior_confidence: float = 0.5,
    ) -> EvaluationReport:
        """Inspects tool output and computes updated confidence + anomalies."""
        anomalies: list[str] = []
        evidence_gained: list[str] = []

        if observation.timed_out or observation.status == "TIMED_OUT":
            anomalies.append(f"Tool '{observation.tool_name}' exceeded execution timeout.")
            return EvaluationReport(
                is_effective=False,
                evidence_gained=[],
                confidence_score=max(0.1, round(prior_confidence - 0.20, 2)),
                needs_more_evidence=True,
                anomalies=anomalies,
                summary=f"{observation.tool_name} timed out after {observation.duration_ms}ms.",
            )

        if observation.exit_code != 0 or observation.status in ("FAILED", "BLOCKED"):
            anomalies.append(
                f"Tool exited with code {observation.exit_code}: {observation.stderr[:200]}"
            )
            return EvaluationReport(
                is_effective=False,
                evidence_gained=[],
                confidence_score=max(0.1, round(prior_confidence - 0.15, 2)),
                needs_more_evidence=True,
                anomalies=anomalies,
                summary=f"{observation.tool_name} failed (exit_code={observation.exit_code}).",
            )

        # Inspect parsed intelligence
        parsed = observation.parsed_results or {}
        stdout_clean = observation.stdout.strip()

        flag_candidates = parsed.get("flag_candidates", [])
        if flag_candidates:
            evidence_gained.extend([f"Flag candidate: {f}" for f in flag_candidates])

        interesting = parsed.get("interesting_strings", [])
        if interesting:
            evidence_gained.append(f"Extracted {len(interesting)} security-relevant strings.")

        if parsed.get("vulnerable") is True:
            evidence_gained.append("SQL/vulnerability injection point confirmed.")

        if parsed.get("embedded_files_found", 0) > 0:
            evidence_gained.append(
                f"Detected {parsed['embedded_files_found']} embedded file signature(s)."
            )

        if parsed.get("is_executable"):
            evidence_gained.append("Confirmed executable binary format.")

        # Detect empty or simulated non-informative results
        is_empty = (not stdout_clean and not parsed) or (
            isinstance(parsed, dict)
            and parsed.get("total_strings_count") == 0
            and not flag_candidates
        )
        if is_empty:
            anomalies.append("Tool returned empty or uninformative output.")
            return EvaluationReport(
                is_effective=False,
                evidence_gained=[],
                confidence_score=max(0.15, round(prior_confidence - 0.10, 2)),
                needs_more_evidence=True,
                anomalies=anomalies,
                summary=f"{observation.tool_name} yielded no actionable evidence.",
            )

        if evidence_gained:
            new_conf = min(0.98, round(prior_confidence + 0.18, 2))
            return EvaluationReport(
                is_effective=True,
                evidence_gained=evidence_gained,
                confidence_score=new_conf,
                needs_more_evidence=False,
                anomalies=[],
                summary=f"{observation.tool_name} succeeded with {len(evidence_gained)} findings.",
            )

        # Ran cleanly (exit 0) but produced generic output without decisive evidence
        return EvaluationReport(
            is_effective=True,
            evidence_gained=[f"Output collected from {observation.tool_name} ({len(stdout_clean)} chars)."],
            confidence_score=round(prior_confidence, 2),
            needs_more_evidence=True,
            anomalies=["No decisive flag or vulnerability confirmation yet."],
            summary=f"{observation.tool_name} completed cleanly; additional verification needed.",
        )
