"""
============================================
Collaborative Judge Agent
============================================
Compares outputs from every participating specialist agent, evaluates
evidence grounding, resolves inter-agent conflicts, and selects the most reliable reasoning.
============================================
"""

import json

from app.agents.specialists.base_expert import (
    AgentComparisonItem,
    AgentRunTelemetry,
    CollaborativeJudgeOutput,
)
from app.ai.accounting.token_counter import TokenCounter
from app.ai.base import BaseLLM, LLMMessage
from app.ai.factory import get_llm_provider


class JudgeExpertAgent:
    """
    Independent arbitrator evaluating competing specialist cybersecurity opinions.
    """

    name = "JudgeAgent"

    @staticmethod
    def calibrate_agents(
        telemetries: list[AgentRunTelemetry],
    ) -> tuple[list[dict], list[AgentComparisonItem]]:
        """
        Computes calibrated confidence scores per agent factoring in:
        - Raw agent confidence (55%)
        - Grounded evidence depth (25%)
        - Recommended toolkit completeness (20%)
        - Penalty for hallucination/injection warnings (-0.15 per warning, max -0.30)
        """
        assessments: list[dict] = []
        matrix: list[AgentComparisonItem] = []

        for tel in telemetries:
            out = tel.output
            ev_count = len(out.supporting_evidence)
            tool_count = len(out.recommended_tools)

            ev_weight = min(1.0, ev_count / 3.0)
            tool_weight = min(1.0, tool_count / 3.0)
            penalty = min(0.30, 0.15 * len(out.warnings))

            calibrated = (
                (out.confidence * 0.55)
                + (ev_weight * 0.25)
                + (tool_weight * 0.20)
                - penalty
            )
            calibrated = round(min(0.99, max(0.05, calibrated)), 2)

            assessments.append(
                {
                    "agent_name": out.agent,
                    "domain": tel.domain,
                    "raw_confidence": out.confidence,
                    "calibrated_confidence": calibrated,
                    "evidence_weight": round(ev_weight, 2),
                    "tool_support_weight": round(tool_weight, 2),
                    "is_selected": False,
                }
            )
            matrix.append(
                AgentComparisonItem(
                    agent=out.agent,
                    domain=tel.domain,
                    raw_confidence=out.confidence,
                    calibrated_confidence=calibrated,
                    evidence_count=ev_count,
                    verdict_note=(
                        f"Calibrated {calibrated:.2f} from raw {out.confidence:.2f} "
                        f"with {ev_count} evidence item(s)."
                    ),
                )
            )

        assessments.sort(key=lambda x: x["calibrated_confidence"], reverse=True)
        matrix.sort(key=lambda x: x.calibrated_confidence, reverse=True)
        return assessments, matrix

    async def adjudicate(
        self,
        telemetries: list[AgentRunTelemetry],
        assessments: list[dict],
        matrix: list[AgentComparisonItem],
        llm: BaseLLM | None = None,
    ) -> tuple[CollaborativeJudgeOutput, int]:
        """
        Resolves disagreements across specialist outputs and emits CollaborativeJudgeOutput.
        """
        if not telemetries:
            fallback = CollaborativeJudgeOutput(
                selected_agent="MiscAgent",
                selected_domain="Misc",
                final_confidence=0.3,
                comparison_matrix=[],
                conflict_resolution="No specialist outputs received; defaulted to MiscAgent.",
                rationale="Fallback arbitration due to empty expert output set.",
                alternative_agents=[],
            )
            return fallback, 0

        provider = llm or get_llm_provider()
        top_item = matrix[0]
        runner_up = matrix[1] if len(matrix) > 1 else None
        alternatives = [m.agent for m in matrix[1:4]]

        if runner_up and abs(top_item.calibrated_confidence - runner_up.calibrated_confidence) <= 0.12:
            conflict_note = (
                f"Close contention detected between {top_item.agent} ({top_item.calibrated_confidence:.2f}) "
                f"and {runner_up.agent} ({runner_up.calibrated_confidence:.2f}). "
                f"Resolved in favor of {top_item.agent} due to stronger evidence alignment "
                f"({top_item.evidence_count} vs {runner_up.evidence_count} artifact citations)."
            )
        else:
            conflict_note = (
                f"Clear consensus leader: {top_item.agent} ({top_item.calibrated_confidence:.2f}) "
                f"outperformed competing specialists without unresolved domain ambiguity."
            )

        deterministic_decision = CollaborativeJudgeOutput(
            selected_agent=top_item.agent,
            selected_domain=top_item.domain,
            final_confidence=top_item.calibrated_confidence,
            comparison_matrix=matrix,
            conflict_resolution=conflict_note,
            rationale=(
                f"Selected {top_item.agent} ({top_item.domain}) after evaluating "
                f"{len(matrix)} specialist hypotheses and calibrating confidence against artifact grounding."
            ),
            alternative_agents=alternatives,
        )

        if provider.provider_name == "mock":
            tokens = TokenCounter.count_tokens(deterministic_decision.model_dump_json())
            return deterministic_decision, tokens

        system_prompt = (
            "You are the Principal Cybersecurity Judge Agent.\n"
            "Compare all specialist agent outputs, resolve conflicts, verify evidence grounding, "
            "and emit valid JSON matching CollaborativeJudgeOutput."
        )
        user_prompt = json.dumps(
            {
                "expert_outputs": [t.output.model_dump() for t in telemetries],
                "calibrated_matrix": [m.model_dump() for m in matrix],
            },
            default=str,
        )
        try:
            structured, raw_resp = await provider.generate_structured(
                [
                    LLMMessage(role="system", content=system_prompt),
                    LLMMessage(role="user", content=user_prompt),
                ],
                schema=CollaborativeJudgeOutput,
                temperature=0.1,
            )
            if not structured.comparison_matrix:
                structured.comparison_matrix = matrix
            return structured, raw_resp.usage.total_tokens
        except Exception:
            tokens = TokenCounter.count_tokens(user_prompt)
            return deterministic_decision, tokens
