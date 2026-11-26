"""
============================================
Prompt Manager Module
============================================
Manages prompt templates, versioning, parameter substitution,
and audit histories.
============================================
"""

from typing import Any

from app.ai.prompts.templates import (
    CLASSIFIER_SYSTEM_PROMPT,
    JUDGE_SYSTEM_PROMPT,
    STRATEGY_PLANNER_SYSTEM_PROMPT,
)


class PromptManager:
    """Central registry and renderer for multi-agent prompts."""

    _TEMPLATES: dict[str, str] = {
        "classifier_system": CLASSIFIER_SYSTEM_PROMPT,
        "judge_system": JUDGE_SYSTEM_PROMPT,
        "strategy_planner_system": STRATEGY_PLANNER_SYSTEM_PROMPT,
    }

    _VERSIONS: dict[str, str] = {
        "classifier_system": "1.0.0",
        "judge_system": "1.0.0",
        "strategy_planner_system": "1.0.0",
    }

    @classmethod
    def get_template(cls, template_name: str) -> str:
        """Retrieves raw prompt template text by identifier."""
        if template_name not in cls._TEMPLATES:
            raise KeyError(f"Prompt template '{template_name}' not registered")
        return cls._TEMPLATES[template_name]

    @classmethod
    def get_version(cls, template_name: str) -> str:
        """Returns the version tag of the template."""
        return cls._VERSIONS.get(template_name, "1.0.0")

    @classmethod
    def format_classifier_user_prompt(
        cls,
        title: str,
        description: str,
        files_info: list[dict[str, Any]],
        evidence_summary: dict[str, Any],
        iocs: list[dict[str, Any]],
    ) -> str:
        """Builds structured input payload prompt for the Classifier Agent."""
        return f"""CHALLENGE TITLE: {title}
CHALLENGE DESCRIPTION:
{description or 'No user description provided.'}

WORKSPACE FILES:
{files_info}

STATIC ANALYSIS EVIDENCE & CHARACTERISTICS:
{evidence_summary}

DETECTED INDICATORS OF COMPROMISE (IOCs):
{iocs}

TASK:
Analyze the provided evidence and classify this CTF challenge into its primary category.
Explain your reasoning, assess alternative hypotheses, and calculate your confidence score.
"""

    @classmethod
    def format_judge_user_prompt(
        cls,
        classification_result: dict[str, Any],
        evidence_summary: dict[str, Any],
    ) -> str:
        """Builds input payload prompt for the SOC Lead Judge Agent."""
        return f"""CLASSIFIER HYPOTHESIS:
{classification_result}

TECHNICAL EVIDENCE SUMMARY:
{evidence_summary}

TASK:
Review the classifier's verdict and reasoning against the evidence.
Decide whether to ACCEPT, ADJUST, or ESCALATE. Recommend the specialist agent to route this challenge to.
"""

    @classmethod
    def format_strategy_user_prompt(
        cls,
        category: str,
        judge_verdict: dict[str, Any],
        evidence_summary: dict[str, Any],
    ) -> str:
        """Builds input payload prompt for the Strategy Planner Agent."""
        return f"""ACCEPTED CATEGORY: {category}
SOC LEAD VERDICT: {judge_verdict}
TECHNICAL EVIDENCE: {evidence_summary}

TASK:
Develop a structured, educational methodology and solution strategy for this challenge.
Specify recommended tools, analytical phases, potential pitfalls, and execution safety rules.
"""
