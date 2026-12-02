"""
============================================
AI Coach & Learning Analytics Pydantic v2 Schemas (Phase 11)
============================================
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CoachChatRequest(BaseModel):
    question: str = Field(min_length=2, description="User question or coaching prompt")
    challenge_id: int | None = None
    solved_challenge_id: int | None = None
    category: str | None = None
    difficulty_mode: str = Field(
        default="beginner",
        description="beginner | intermediate | expert",
    )
    guidance_style: str = Field(
        default="interactive",
        description="hints_only | step_by_step | interactive | qa | concept | command | tool | mistakes | alternative",
    )


class ExplainRequest(BaseModel):
    challenge_id: int | None = None
    solved_challenge_id: int | None = None
    category: str | None = None
    question: str = Field(
        default="Why did the AI choose this tool and approach?",
        min_length=2,
    )
    difficulty_mode: str = Field(default="intermediate")
    guidance_style: str = Field(default="tool")


class XAIExplanationResponse(BaseModel):
    decision_summary: str
    evidence_used: list[str]
    confidence_score: float
    supporting_tool_outputs: list[dict[str, Any]]
    alternative_approaches: list[str]
    common_mistakes: list[str]
    risk_assessment: str
    learning_notes: list[str]
    difficulty_mode: str
    guidance_style: str
    concepts_involved: list[str]


class CoachChatResponse(BaseModel):
    session_id: int
    challenge_id: int | None = None
    solved_challenge_id: int | None = None
    category: str
    difficulty_mode: str
    guidance_style: str
    user_question: str
    coach_response: str
    explanation: XAIExplanationResponse
    rag_hits_used: int
    response_time_ms: int
    workflow_trace: list[str] = Field(default_factory=list)
    created_at: datetime


class LearningProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    preferred_mode: str
    challenges_solved: int
    total_attempts: int
    success_rate: float
    avg_solving_time_ms: int
    avg_retry_count: float
    learning_streak_days: int
    total_coaching_sessions: int
    weak_areas: list[str]
    strong_areas: list[str]
    category_performance: dict[str, Any]
    tool_usage_stats: dict[str, int]
    confidence_trends: list[dict[str, Any]]


class SkillAssessmentItemResponse(BaseModel):
    category: str
    skill_score: float
    proficiency_level: str
    challenges_attempted: int
    challenges_solved: int
    avg_confidence: float
    recommendations: list[str]


class SkillsMatrixResponse(BaseModel):
    user_id: int
    overall_skill_index: float
    weak_areas: list[str]
    strong_areas: list[str]
    skills: list[SkillAssessmentItemResponse]


class RecommendationItemResponse(BaseModel):
    id: int | None = None
    category: str
    title: str
    recommendation_type: str
    difficulty_target: str
    estimated_time_minutes: int
    priority_score: float
    rationale: str
    resource_links: list[str]
    status: str = "ACTIVE"


class RecommendationsBundleResponse(BaseModel):
    user_id: int
    preferred_difficulty_progression: str
    recommended_practice_frequency: str
    total_estimated_minutes: int
    recommendations: list[RecommendationItemResponse]


class LearningHistoryItemResponse(BaseModel):
    id: int
    challenge_id: int | None = None
    solved_challenge_id: int | None = None
    category: str
    difficulty: str
    outcome: str
    solving_time_ms: int
    retry_count: int
    confidence_score: float
    tools_used: list[str]
    concepts_learned: list[str]
    activity_date: str


class ProgressDashboardResponse(BaseModel):
    user_id: int
    challenges_solved: int
    total_attempts: int
    success_rate: float
    learning_streak_days: int
    total_coaching_sessions: int
    category_distribution: dict[str, Any]
    weekly_activity: list[dict[str, Any]]
    monthly_activity: list[dict[str, Any]]
    confidence_trends: list[dict[str, Any]]
    tool_usage_stats: dict[str, int]
    recent_timeline: list[LearningHistoryItemResponse]


class ProgressReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    report_type: str
    title: str
    summary: str
    metrics_snapshot: dict[str, Any]
    weak_areas: list[str]
    strong_areas: list[str]
    improvement_plan: list[str]
    markdown_content: str
    html_content: str
    pdf_base64: str
    created_at: datetime


class CoachPerformanceMetricsResponse(BaseModel):
    learning_improvement_score: float
    hint_effectiveness_rate: float
    challenge_completion_improvement: float
    user_engagement_sessions: int
    recommendation_accuracy: float
    skill_prediction_accuracy: float
    explanation_quality_score: float
    average_coaching_time_ms: float
