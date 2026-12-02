"""
============================================
Collaborative Planner Agent
============================================
Constructs step-by-step analytical plans, ordered tool sequences,
execution priorities, fallback strategies, completion time, and complexity.
Strictly non-exploitative (reasoning & verification guidance only).
============================================
"""

import json

from app.agents.specialists.base_expert import (
    AgentContext,
    AgentRunTelemetry,
    CollaborativeJudgeOutput,
    ExecutionPlanOutput,
    PlanStep,
)
from app.ai.accounting.token_counter import TokenCounter
from app.ai.base import BaseLLM, LLMMessage
from app.ai.factory import get_llm_provider


class PlannerExpertAgent:
    """Builds prioritized, educational multi-step solving roadmaps."""

    name = "PlannerAgent"

    async def create_plan(
        self,
        context: AgentContext,
        judge_decision: CollaborativeJudgeOutput,
        winning_telemetry: AgentRunTelemetry | None,
        llm: BaseLLM | None = None,
    ) -> tuple[ExecutionPlanOutput, int]:
        """Generates a structured execution plan grounded in Judge arbitration."""
        domain = judge_decision.selected_domain
        tools = (
            list(winning_telemetry.output.recommended_tools)
            if winning_telemetry and winning_telemetry.output.recommended_tools
            else ["file", "strings"]
        )
        difficulty = str(context.challenge_metadata.get("difficulty", "medium")).upper()
        complexity_map = {"EASY": "LOW", "MEDIUM": "MEDIUM", "HARD": "HIGH", "INSANE": "EXPERT"}
        est_complexity = complexity_map.get(difficulty, "MEDIUM")
        eta_map = {"LOW": 10, "MEDIUM": 20, "HIGH": 35, "EXPERT": 60}
        est_time = eta_map.get(est_complexity, 20)

        first_tool = tools[0] if len(tools) > 0 else "file"
        second_tool = tools[1] if len(tools) > 1 else first_tool
        third_tool = tools[2] if len(tools) > 2 else second_tool

        steps = [
            PlanStep(
                step_number=1,
                title=f"Baseline Verification ({domain})",
                description=(
                    f"Validate workspace file headers, metadata, and static indicators "
                    f"for the hypothesized {domain} vector."
                ),
                tool=first_tool,
                priority="CRITICAL",
            ),
            PlanStep(
                step_number=2,
                title=f"Deep {domain} Inspection",
                description=(
                    f"Apply {second_tool} inside the isolated sandbox to examine core structures, "
                    "encodings, or vulnerable control paths."
                ),
                tool=second_tool,
                priority="HIGH",
            ),
            PlanStep(
                step_number=3,
                title="Hypothesis Cross-Check & Artifact Extraction",
                description=(
                    f"Correlate findings using {third_tool} and document reproducible derivation steps "
                    "without running unverified exploits."
                ),
                tool=third_tool,
                priority="MEDIUM",
            ),
        ]

        fallbacks = [
            f"If {domain} path stalls, pivot to runner-up specialist: {alt}"
            for alt in judge_decision.alternative_agents[:2]
        ] or ["Re-run broader static entropy and signature scans across all extracted artifacts."]

        deterministic_plan = ExecutionPlanOutput(
            steps=steps,
            tool_order=tools,
            execution_priority=["CRITICAL", "HIGH", "MEDIUM"],
            fallback_strategies=fallbacks,
            estimated_time_minutes=est_time,
            estimated_complexity=est_complexity,
            safety_boundary=(
                "Autonomous reasoning & static/controlled inspection plan only; "
                "automated exploitation is strictly disabled."
            ),
        )

        provider = llm or get_llm_provider()
        if provider.provider_name == "mock":
            tokens = TokenCounter.count_tokens(deterministic_plan.model_dump_json())
            return deterministic_plan, tokens

        system_prompt = (
            "You are the Lead CTF Strategy Planner Agent.\n"
            "Produce an ordered, non-exploitative analytical plan matching ExecutionPlanOutput JSON."
        )
        user_prompt = json.dumps(
            {
                "judge_decision": judge_decision.model_dump(),
                "winning_reasoning": winning_telemetry.output.model_dump() if winning_telemetry else {},
                "challenge_metadata": context.challenge_metadata,
            },
            default=str,
        )
        try:
            structured, raw_resp = await provider.generate_structured(
                [
                    LLMMessage(role="system", content=system_prompt),
                    LLMMessage(role="user", content=user_prompt),
                ],
                schema=ExecutionPlanOutput,
                temperature=0.2,
            )
            return structured, raw_resp.usage.total_tokens
        except Exception:
            tokens = TokenCounter.count_tokens(user_prompt)
            return deterministic_plan, tokens
