"""ai_classification_engine_schema

Revision ID: 004_ai_classification_engine
Revises: 003_static_analysis_engine
Create Date: 2026-11-26 22:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "004_ai_classification_engine"
down_revision: Union[str, None] = "003_static_analysis_engine"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create ai_jobs table
    op.create_table(
        "ai_jobs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="PENDING", nullable=False),
        sa.Column("provider", sa.String(length=50), server_default="mock", nullable=False),
        sa.Column("model", sa.String(length=100), server_default="mock-model", nullable=False),
        sa.Column("total_tokens", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_cost_usd", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("execution_time_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("summary", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_ai_jobs_id"), "ai_jobs", ["id"], unique=False)
    op.create_index(op.f("ix_ai_jobs_challenge_id"), "ai_jobs", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_ai_jobs_status"), "ai_jobs", ["status"], unique=False)

    # 2. Create ai_decisions table
    op.create_table(
        "ai_decisions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("decision_type", sa.String(length=50), nullable=False),
        sa.Column("primary_category", sa.String(length=50), nullable=False),
        sa.Column("confidence_score", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("reasoning_summary", sa.Text(), nullable=False),
        sa.Column("evidence_used", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("alternative_categories", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("recommended_specialist", sa.String(length=100), nullable=True),
        sa.Column("solution_strategy", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("risks_and_pitfalls", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("raw_decision", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["ai_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_ai_decisions_id"), "ai_decisions", ["id"], unique=False)
    op.create_index(op.f("ix_ai_decisions_job_id"), "ai_decisions", ["job_id"], unique=False)
    op.create_index(op.f("ix_ai_decisions_challenge_id"), "ai_decisions", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_ai_decisions_decision_type"), "ai_decisions", ["decision_type"], unique=False)
    op.create_index(op.f("ix_ai_decisions_primary_category"), "ai_decisions", ["primary_category"], unique=False)

    # 3. Create ai_reasoning table
    op.create_table(
        "ai_reasoning",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("step_name", sa.String(length=100), nullable=False),
        sa.Column("agent_role", sa.String(length=100), nullable=False),
        sa.Column("reasoning_text", sa.Text(), nullable=False),
        sa.Column("confidence_score", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("supporting_evidence", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("alternatives_considered", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["ai_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_ai_reasoning_id"), "ai_reasoning", ["id"], unique=False)
    op.create_index(op.f("ix_ai_reasoning_job_id"), "ai_reasoning", ["job_id"], unique=False)
    op.create_index(op.f("ix_ai_reasoning_step_name"), "ai_reasoning", ["step_name"], unique=False)

    # 4. Create prompt_history table
    op.create_table(
        "prompt_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("prompt_name", sa.String(length=100), nullable=False),
        sa.Column("prompt_version", sa.String(length=20), server_default="1.0.0", nullable=False),
        sa.Column("system_prompt", sa.Text(), nullable=False),
        sa.Column("user_prompt", sa.Text(), nullable=False),
        sa.Column("response_text", sa.Text(), nullable=False),
        sa.Column("tokens_used", sa.Integer(), server_default="0", nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["ai_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_prompt_history_id"), "prompt_history", ["id"], unique=False)
    op.create_index(op.f("ix_prompt_history_job_id"), "prompt_history", ["job_id"], unique=False)
    op.create_index(op.f("ix_prompt_history_prompt_name"), "prompt_history", ["prompt_name"], unique=False)

    # 5. Create llm_usage table
    op.create_table(
        "llm_usage",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("prompt_tokens", sa.Integer(), server_default="0", nullable=False),
        sa.Column("completion_tokens", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_tokens", sa.Integer(), server_default="0", nullable=False),
        sa.Column("cost_usd", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("latency_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["ai_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_llm_usage_id"), "llm_usage", ["id"], unique=False)
    op.create_index(op.f("ix_llm_usage_job_id"), "llm_usage", ["job_id"], unique=False)
    op.create_index(op.f("ix_llm_usage_provider"), "llm_usage", ["provider"], unique=False)
    op.create_index(op.f("ix_llm_usage_model"), "llm_usage", ["model"], unique=False)

    # 6. Create classification_history table
    op.create_table(
        "classification_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("ai_job_id", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("confidence", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("justification", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ai_job_id"], ["ai_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_classification_history_id"), "classification_history", ["id"], unique=False)
    op.create_index(op.f("ix_classification_history_challenge_id"), "classification_history", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_classification_history_ai_job_id"), "classification_history", ["ai_job_id"], unique=False)
    op.create_index(op.f("ix_classification_history_category"), "classification_history", ["category"], unique=False)


def downgrade() -> None:
    op.drop_table("classification_history")
    op.drop_table("llm_usage")
    op.drop_table("prompt_history")
    op.drop_table("ai_reasoning")
    op.drop_table("ai_decisions")
    op.drop_table("ai_jobs")
