"""solver_and_writeups_schema

Revision ID: 009_solver_and_writeups
Revises: 008_memory_and_rag
Create Date: 2026-12-02 10:40:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "009_solver_and_writeups"
down_revision: Union[str, None] = "008_memory_and_rag"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. solved_challenges
    op.create_table(
        "solved_challenges",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="RUNNING", nullable=False),
        sa.Column("category", sa.String(length=60), server_default="Misc", nullable=False),
        sa.Column("difficulty", sa.String(length=30), server_default="medium", nullable=False),
        sa.Column("verified_flag", sa.String(length=255), nullable=True),
        sa.Column("confidence_score", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("retry_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("tool_execution_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_duration_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("rag_memories_used", sa.Integer(), server_default="0", nullable=False),
        sa.Column("memory_updated", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("stop_reason", sa.Text(), nullable=True),
        sa.Column("timeline_events", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("summary", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_solved_challenges_id"), "solved_challenges", ["id"], unique=False)
    op.create_index(op.f("ix_solved_challenges_challenge_id"), "solved_challenges", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_solved_challenges_status"), "solved_challenges", ["status"], unique=False)

    # 2. solution_history
    op.create_table(
        "solution_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("solved_challenge_id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("step_number", sa.Integer(), nullable=False),
        sa.Column("phase_name", sa.String(length=80), nullable=False),
        sa.Column("agent_name", sa.String(length=80), nullable=False),
        sa.Column("tool_name", sa.String(length=100), nullable=True),
        sa.Column("action_summary", sa.Text(), nullable=False),
        sa.Column("outcome_status", sa.String(length=30), server_default="COMPLETED", nullable=False),
        sa.Column("reasoning_excerpt", sa.Text(), server_default="", nullable=False),
        sa.Column("duration_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["solved_challenge_id"], ["solved_challenges.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_solution_history_id"), "solution_history", ["id"], unique=False)
    op.create_index(op.f("ix_solution_history_solved_challenge_id"), "solution_history", ["solved_challenge_id"], unique=False)

    # 3. verification_history
    op.create_table(
        "verification_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("solved_challenge_id", sa.Integer(), nullable=False),
        sa.Column("verification_method", sa.String(length=60), nullable=False),
        sa.Column("candidate_flag", sa.String(length=255), nullable=True),
        sa.Column("pattern_matched", sa.String(length=120), nullable=True),
        sa.Column("is_verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("evidence_reference", sa.Text(), server_default="", nullable=False),
        sa.Column("details", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["solved_challenge_id"], ["solved_challenges.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_verification_history_id"), "verification_history", ["id"], unique=False)
    op.create_index(op.f("ix_verification_history_solved_challenge_id"), "verification_history", ["solved_challenge_id"], unique=False)

    # 4. writeups
    op.create_table(
        "writeups",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("solved_challenge_id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("executive_summary", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("difficulty", sa.String(length=30), nullable=False),
        sa.Column("evidence_collected", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("reasoning_summary", sa.Text(), nullable=False),
        sa.Column("tool_executions", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("results_summary", sa.Text(), nullable=False),
        sa.Column("verified_flag", sa.String(length=255), nullable=True),
        sa.Column("lessons_learned", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("recommendations", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("markdown_content", sa.Text(), nullable=False),
        sa.Column("html_content", sa.Text(), nullable=False),
        sa.Column("pdf_base64", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["solved_challenge_id"], ["solved_challenges.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_writeups_id"), "writeups", ["id"], unique=False)
    op.create_index(op.f("ix_writeups_solved_challenge_id"), "writeups", ["solved_challenge_id"], unique=False)

    # 5. completion_metrics
    op.create_table(
        "completion_metrics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("solved_challenge_id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("solve_rate", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("solving_time_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("retry_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("memory_hits_used", sa.Integer(), server_default="0", nullable=False),
        sa.Column("tool_execution_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("verification_accuracy", sa.Float(), server_default="1.0", nullable=False),
        sa.Column("explanation_completeness", sa.Float(), server_default="1.0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["solved_challenge_id"], ["solved_challenges.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_completion_metrics_id"), "completion_metrics", ["id"], unique=False)


def downgrade() -> None:
    op.drop_table("completion_metrics")
    op.drop_table("writeups")
    op.drop_table("verification_history")
    op.drop_table("solution_history")
    op.drop_table("solved_challenges")
