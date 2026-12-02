"""coach_and_learning_schema

Revision ID: 010_coach_and_learning
Revises: 009_solver_and_writeups
Create Date: 2026-12-02 11:05:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "010_coach_and_learning"
down_revision: Union[str, None] = "009_solver_and_writeups"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "learning_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("preferred_mode", sa.String(length=30), server_default="beginner", nullable=False),
        sa.Column("challenges_solved", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("success_rate", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("avg_solving_time_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("avg_retry_count", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("learning_streak_days", sa.Integer(), server_default="1", nullable=False),
        sa.Column("total_coaching_sessions", sa.Integer(), server_default="0", nullable=False),
        sa.Column("weak_areas", sa.JSON(), nullable=False),
        sa.Column("strong_areas", sa.JSON(), nullable=False),
        sa.Column("category_performance", sa.JSON(), nullable=False),
        sa.Column("tool_usage_stats", sa.JSON(), nullable=False),
        sa.Column("confidence_trends", sa.JSON(), nullable=False),
        sa.Column("last_active_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index("ix_learning_profiles_id", "learning_profiles", ["id"])
    op.create_index("ix_learning_profiles_user_id", "learning_profiles", ["user_id"])

    op.create_table(
        "skill_assessments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("skill_score", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("proficiency_level", sa.String(length=30), server_default="Novice", nullable=False),
        sa.Column("challenges_attempted", sa.Integer(), server_default="0", nullable=False),
        sa.Column("challenges_solved", sa.Integer(), server_default="0", nullable=False),
        sa.Column("avg_confidence", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("recommendations", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_skill_assessments_user_id", "skill_assessments", ["user_id"])
    op.create_index("ix_skill_assessments_category", "skill_assessments", ["category"])

    op.create_table(
        "learning_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=True),
        sa.Column("solved_challenge_id", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(length=60), server_default="Miscellaneous", nullable=False),
        sa.Column("difficulty", sa.String(length=30), server_default="medium", nullable=False),
        sa.Column("outcome", sa.String(length=30), server_default="IN_PROGRESS", nullable=False),
        sa.Column("solving_time_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("retry_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("confidence_score", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("tools_used", sa.JSON(), nullable=False),
        sa.Column("concepts_learned", sa.JSON(), nullable=False),
        sa.Column("activity_date", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["solved_challenge_id"], ["solved_challenges.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_learning_history_user_id", "learning_history", ["user_id"])

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("recommendation_type", sa.String(length=50), nullable=False),
        sa.Column("difficulty_target", sa.String(length=30), server_default="medium", nullable=False),
        sa.Column("estimated_time_minutes", sa.Integer(), server_default="45", nullable=False),
        sa.Column("priority_score", sa.Float(), server_default="0.8", nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("resource_links", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="ACTIVE", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_recommendations_user_id", "recommendations", ["user_id"])

    op.create_table(
        "progress_reports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("report_type", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("metrics_snapshot", sa.JSON(), nullable=False),
        sa.Column("weak_areas", sa.JSON(), nullable=False),
        sa.Column("strong_areas", sa.JSON(), nullable=False),
        sa.Column("improvement_plan", sa.JSON(), nullable=False),
        sa.Column("markdown_content", sa.Text(), nullable=False),
        sa.Column("html_content", sa.Text(), nullable=False),
        sa.Column("pdf_base64", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_progress_reports_user_id", "progress_reports", ["user_id"])

    op.create_table(
        "coaching_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=True),
        sa.Column("solved_challenge_id", sa.Integer(), nullable=True),
        sa.Column("difficulty_mode", sa.String(length=30), server_default="beginner", nullable=False),
        sa.Column("guidance_style", sa.String(length=40), server_default="interactive", nullable=False),
        sa.Column("user_question", sa.Text(), nullable=False),
        sa.Column("coach_response", sa.Text(), nullable=False),
        sa.Column("explanation_payload", sa.JSON(), nullable=False),
        sa.Column("rag_hits_used", sa.Integer(), server_default="0", nullable=False),
        sa.Column("helpful_rating", sa.Float(), server_default="1.0", nullable=False),
        sa.Column("response_time_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["solved_challenge_id"], ["solved_challenges.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_coaching_sessions_user_id", "coaching_sessions", ["user_id"])


def downgrade() -> None:
    op.drop_table("coaching_sessions")
    op.drop_table("progress_reports")
    op.drop_table("recommendations")
    op.drop_table("learning_history")
    op.drop_table("skill_assessments")
    op.drop_table("learning_profiles")
