"""
============================================
Multi-Agent Pydantic Schemas
============================================
Contracts for structured reasoning outputs from LLM agents.
============================================
"""

from pydantic import BaseModel, Field


class AlternativeCategory(BaseModel):
    category: str
    probability: float = Field(ge=0.0, le=1.0)
    rationale: str


class ClassifierOutput(BaseModel):
    """Structured hypothesis from the Triage Classifier Agent."""

    category: str = Field(description="Classified CTF category")
    confidence: float = Field(ge=0.0, le=1.0, description="Calibrated confidence score")
    reasoning: str = Field(description="Detailed explainable reasoning (XAI)")
    alternative_categories: list[AlternativeCategory] = Field(default_factory=list)
    key_evidence: list[str] = Field(default_factory=list)
    identified_indicators: list[str] = Field(default_factory=list)
    recommended_tools: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)


class JudgeOutput(BaseModel):
    """Structured evaluation from the SOC Lead Judge Agent."""

    verdict: str = Field(description="ACCEPT, ADJUST, or ESCALATE")
    justification: str = Field(description="Critique and evaluation of the evidence and reasoning")
    confirmed_category: str = Field(description="Final authorized category")
    confidence_score: float = Field(ge=0.0, le=1.0)
    recommended_specialist: str = Field(description="Specialist agent to route to")
    recommended_tools: list[str] = Field(default_factory=list)
    evidence_coverage: str = Field(description="Assessment of evidence sufficiency")


class StrategyPhase(BaseModel):
    phase_name: str
    objective: str
    tools: list[str] = Field(default_factory=list)


class StrategyOutput(BaseModel):
    """Structured educational methodology from the Strategy Planner Agent."""

    category: str
    title: str
    phases: list[StrategyPhase] = Field(default_factory=list)
    recommended_tools: list[str] = Field(default_factory=list)
    pitfalls: list[str] = Field(default_factory=list)
    safety_guidelines: str = Field(description="Safety boundaries and sandbox execution rules")
