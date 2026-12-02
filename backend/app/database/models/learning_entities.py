"""
============================================
AI Coach & Personalized Learning ORM Models (Phase 11)
============================================
Entities:
- LearningProfile
- SkillAssessment
- LearningHistory
- Recommendation
- ProgressReport
- CoachingSession
============================================
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.user import User


class LearningProfile(Base, TimestampMixin):
    """Per-user adaptive learning profile, streaks, weak/strong areas, and coaching stats."""

    __tablename__ = "learning_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    preferred_mode: Mapped[str] = mapped_column(
        String(30), default="beginner", nullable=False
    )  # beginner, intermediate, expert
    challenges_solved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    success_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    avg_solving_time_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_retry_count: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    learning_streak_days: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    total_coaching_sessions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    weak_areas: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    strong_areas: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    category_performance: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    tool_usage_stats: Mapped[dict[str, int]] = mapped_column(JSON, default=dict, nullable=False)
    confidence_trends: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    last_active_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship("User")


class SkillAssessment(Base, TimestampMixin):
    """Per-category skill proficiency assessment across the 8 CTF domains."""

    __tablename__ = "skill_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    skill_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    proficiency_level: Mapped[str] = mapped_column(String(30), default="Novice", nullable=False)
    challenges_attempted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    challenges_solved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    recommendations: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)


class LearningHistory(Base, TimestampMixin):
    """Chronological learning activity entry recorded per challenge/study interaction."""

    __tablename__ = "learning_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    challenge_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("challenges.id", ondelete="SET NULL"), nullable=True, index=True
    )
    solved_challenge_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("solved_challenges.id", ondelete="SET NULL"), nullable=True
    )
    category: Mapped[str] = mapped_column(String(60), default="Miscellaneous", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), default="medium", nullable=False)
    outcome: Mapped[str] = mapped_column(String(30), default="IN_PROGRESS", nullable=False)
    solving_time_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tools_used: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    concepts_learned: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    activity_date: Mapped[str] = mapped_column(String(20), nullable=False)


class Recommendation(Base, TimestampMixin):
    """Personalized challenge, concept review, resource, and certification recommendations."""

    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    recommendation_type: Mapped[str] = mapped_column(String(50), nullable=False)
    difficulty_target: Mapped[str] = mapped_column(String(30), default="medium", nullable=False)
    estimated_time_minutes: Mapped[int] = mapped_column(Integer, default=45, nullable=False)
    priority_score: Mapped[float] = mapped_column(Float, default=0.8, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    resource_links: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE", nullable=False)


class ProgressReport(Base, TimestampMixin):
    """Generated periodic, skill, performance, and improvement reports with MD/HTML/PDF."""

    __tablename__ = "progress_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    report_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    metrics_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    weak_areas: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    strong_areas: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    improvement_plan: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    markdown_content: Mapped[str] = mapped_column(Text, nullable=False)
    html_content: Mapped[str] = mapped_column(Text, nullable=False)
    pdf_base64: Mapped[str] = mapped_column(Text, nullable=False)


class CoachingSession(Base, TimestampMixin):
    """Interactive AI Coach question, evidence-based explanation (no CoT), and latency log."""

    __tablename__ = "coaching_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    challenge_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("challenges.id", ondelete="SET NULL"), nullable=True, index=True
    )
    solved_challenge_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("solved_challenges.id", ondelete="SET NULL"), nullable=True
    )
    difficulty_mode: Mapped[str] = mapped_column(String(30), default="beginner", nullable=False)
    guidance_style: Mapped[str] = mapped_column(String(40), default="interactive", nullable=False)
    user_question: Mapped[str] = mapped_column(Text, nullable=False)
    coach_response: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    rag_hits_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    helpful_rating: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    response_time_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
