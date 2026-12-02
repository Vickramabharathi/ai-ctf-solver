"""
============================================
Reflection Agent Component (Phase 8)
============================================
Single responsibility: diagnoses why a previous attempt failed and generates
concise, evidence-based corrective guidance without exposing private CoT.
============================================
"""

import json

from app.ai.base import BaseLLM, LLMMessage
from app.ai.factory import get_llm_provider
from app.reasoning.schemas import (
    ExecutionObservation,
    FailureDiagnosis,
    ReflectionSummary,
    StrategyCandidate,
)


class ReflectionAgent:
    """Produces structured post-attempt reflections to guide StrategyOptimizer."""

    @staticmethod
    async def reflect(
        challenge_description: str,
        strategy: StrategyCandidate,
        observation: ExecutionObservation,
        diagnosis: FailureDiagnosis,
        supporting_evidence: list[str],
        previous_confidence: float,
        llm: BaseLLM | None = None,
    ) -> ReflectionSummary:
        """
        Synthesizes an evidence-grounded reflection answering:
        - What happened?
        - What was expected?
        - What went wrong?
        - Why might it have failed?
        - Which assumptions were incorrect?
        - What information is missing?
        - What should be changed?
        """
        deterministic = ReflectionSummary(
            what_happened=(
                f"Executed tool '{strategy.tool_name}' with args {strategy.arguments} "
                f"(status={observation.status}, exit_code={observation.exit_code})."
            ),
            what_was_expected=strategy.expected_outcome,
            what_went_wrong=f"[{diagnosis.failure_category}] {diagnosis.error_message}",
            why_it_failed=diagnosis.root_cause,
            incorrect_assumptions=[
                f"Assumed '{strategy.tool_name}' alone would confirm {strategy.domain} artifact.",
            ],
            missing_information=[
                "Additional artifact headers, deeper strings/encoding layers, or alternative tool output."
            ],
            recommended_changes=[
                f"Do not repeat signature {strategy.signature()[:8]}; switch to complementary tool or inspect metadata."
            ],
            confidence_delta=-0.10 if diagnosis.failure_category != "EMPTY_RESULTS" else -0.05,
        )

        provider = llm or get_llm_provider()
        if provider.provider_name == "mock":
            if diagnosis.failure_category == "TIMEOUT_ERROR":
                deterministic.recommended_changes = [
                    "Switch to faster lightweight static inspection (e.g. 'file' or 'strings') or tighten timeout."
                ]
            elif diagnosis.failure_category == "INCORRECT_PARAMETERS":
                deterministic.recommended_changes = [
                    "Replace invalid CLI flags with minimal whitelisted arguments."
                ]
            elif diagnosis.failure_category in ("EMPTY_RESULTS", "UNSUCCESSFUL_STRATEGY"):
                deterministic.recommended_changes = [
                    "Pivot to a secondary tool in the domain toolkit (e.g., readelf, binwalk, exiftool, hashid)."
                ]
            return deterministic

        system_prompt = (
            "You are the Reflection Agent in a cybersecurity reasoning loop.\n"
            "Do NOT include private chain-of-thought. Return ONLY concise, evidence-based JSON "
            "matching ReflectionSummary schema."
        )
        user_prompt = json.dumps(
            {
                "challenge_description": challenge_description[:1000],
                "previous_strategy": strategy.model_dump(),
                "tool_observation": {
                    "status": observation.status,
                    "exit_code": observation.exit_code,
                    "stderr": observation.stderr[:400],
                    "stdout_preview": observation.stdout[:400],
                },
                "failure_diagnosis": diagnosis.model_dump(),
                "supporting_evidence": supporting_evidence,
                "previous_confidence": previous_confidence,
            },
            default=str,
        )
        try:
            structured, _ = await provider.generate_structured(
                [
                    LLMMessage(role="system", content=system_prompt),
                    LLMMessage(role="user", content=user_prompt),
                ],
                schema=ReflectionSummary,
                temperature=0.15,
            )
            return structured
        except Exception:
            return deterministic
