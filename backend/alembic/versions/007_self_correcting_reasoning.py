"""self_correcting_reasoning_schema

Revision ID: 007_self_correcting_reasoning
Revises: 006_multi_agent_reasoning
Create Date: 2026-12-02 09:20:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "007_self_correcting_reasoning"
down_revision: Union[str, None] = "006_multi_agent_reasoning"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. reasoning_sessions
    op.create_table(
        "reasoning_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="PENDING", nullable=False),
        sa.Column("current_attempt", sa.Integer(), server_default="0", nullable=False),
        sa.Column("max_retries", sa.Integer(), server_default="3", nullable=False),
        sa.Column("per_tool_timeout_seconds", sa.Integer(), server_default="60", nullable=False),
        sa.Column("total_timeout_seconds", sa.Integer(), server_default="300", nullable=False),
        sa.Column("primary_domain", sa.String(length=60), server_default="Misc", nullable=False),
        sa.Column("final_confidence", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("verified_flag", sa.String(length=255), nullable=True),
        sa.Column("stop_reason", sa.Text(), nullable=True),
        sa.Column("checkpoint_thread_id", sa.String(length=100), nullable=False),
        sa.Column("provider", sa.String(length=50), server_default="mock", nullable=False),
        sa.Column("model", sa.String(length=100), server_default="mock-model", nullable=False),
        sa.Column("summary", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_reasoning_sessions_id"), "reasoning_sessions", ["id"], unique=False)
    op.create_index(op.f("ix_reasoning_sessions_challenge_id"), "reasoning_sessions", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_reasoning_sessions_status"), "reasoning_sessions", ["status"], unique=False)

    # 2. strategy_history
    op.create_table(
        "strategy_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("strategy_signature", sa.String(length=128), nullable=False),
        sa.Column("domain", sa.String(length=60), nullable=False),
        sa.Column("tool_name", sa.String(length=100), nullable=False),
        sa.Column("arguments", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("target_file", sa.String(length=255), nullable=True),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("expected_outcome", sa.Text(), nullable=False),
        sa.Column("evidence_relevance", sa.Float(), server_default="0.5", nullable=False),
        sa.Column("expected_success_prob", sa.Float(), server_default="0.5", nullable=False),
        sa.Column("execution_cost", sa.Float(), server_default="0.2", nullable=False),
        sa.Column("risk_level", sa.String(length=20), server_default="LOW", nullable=False),
        sa.Column("rank_score", sa.Float(), server_default="0.5", nullable=False),
        sa.Column("status", sa.String(length=30), server_default="PROPOSED", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["reasoning_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_strategy_history_id"), "strategy_history", ["id"], unique=False)
    op.create_index(op.f("ix_strategy_history_session_id"), "strategy_history", ["session_id"], unique=False)
    op.create_index(
        op.f("ix_strategy_history_strategy_signature"),
        "strategy_history",
        ["strategy_signature"],
        unique=False,
    )

    # 3. reasoning_attempts
    op.create_table(
        "reasoning_attempts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("strategy_id", sa.Integer(), nullable=True),
        sa.Column("tool_name", sa.String(length=100), nullable=False),
        sa.Column("tool_args", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("target_file", sa.String(length=255), nullable=True),
        sa.Column("execution_job_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=30), server_default="PENDING", nullable=False),
        sa.Column("result_summary", sa.Text(), server_default="", nullable=False),
        sa.Column("confidence_score", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("duration_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["reasoning_sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["strategy_id"], ["strategy_history.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_reasoning_attempts_id"), "reasoning_attempts", ["id"], unique=False)
    op.create_index(op.f("ix_reasoning_attempts_session_id"), "reasoning_attempts", ["session_id"], unique=False)

    # 4. failure_records
    op.create_table(
        "failure_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("attempt_id", sa.Integer(), nullable=False),
        sa.Column("failure_category", sa.String(length=60), nullable=False),
        sa.Column("severity", sa.String(length=20), server_default="MEDIUM", nullable=False),
        sa.Column("error_message", sa.Text(), nullable=False),
        sa.Column("root_cause", sa.Text(), nullable=False),
        sa.Column("evidence_snapshot", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["attempt_id"], ["reasoning_attempts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id"], ["reasoning_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_failure_records_id"), "failure_records", ["id"], unique=False)
    op.create_index(op.f("ix_failure_records_session_id"), "failure_records", ["session_id"], unique=False)
    op.create_index(op.f("ix_failure_records_attempt_id"), "failure_records", ["attempt_id"], unique=False)
    op.create_index(
        op.f("ix_failure_records_failure_category"),
        "failure_records",
        ["failure_category"],
        unique=False,
    )

    # 5. reflection_records
    op.create_table(
        "reflection_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("attempt_id", sa.Integer(), nullable=False),
        sa.Column("what_happened", sa.Text(), nullable=False),
        sa.Column("what_was_expected", sa.Text(), nullable=False),
        sa.Column("what_went_wrong", sa.Text(), nullable=False),
        sa.Column("why_it_failed", sa.Text(), nullable=False),
        sa.Column("incorrect_assumptions", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("missing_information", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("recommended_changes", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("confidence_delta", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["attempt_id"], ["reasoning_attempts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id"], ["reasoning_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_reflection_records_id"), "reflection_records", ["id"], unique=False)
    op.create_index(op.f("ix_reflection_records_session_id"), "reflection_records", ["session_id"], unique=False)

    # 6. retry_history
    op.create_table(
        "retry_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("decision", sa.String(length=50), nullable=False),
        sa.Column("retry_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("backoff_seconds", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["reasoning_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_retry_history_id"), "retry_history", ["id"], unique=False)
    op.create_index(op.f("ix_retry_history_session_id"), "retry_history", ["session_id"], unique=False)

    # 7. success_verifications
    op.create_table(
        "success_verifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("attempt_id", sa.Integer(), nullable=True),
        sa.Column("verification_method", sa.String(length=50), nullable=False),
        sa.Column("is_verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("candidate_flag", sa.String(length=255), nullable=True),
        sa.Column("evidence_reference", sa.Text(), server_default="", nullable=False),
        sa.Column("verification_details", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["attempt_id"], ["reasoning_attempts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["session_id"], ["reasoning_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_success_verifications_id"), "success_verifications", ["id"], unique=False)
    op.create_index(op.f("ix_success_verifications_session_id"), "success_verifications", ["session_id"], unique=False)


def downgrade() -> None:
    op.drop_table("success_verifications")
    op.drop_table("retry_history")
    op.drop_table("reflection_records")
    op.drop_table("failure_records")
    op.drop_table("reasoning_attempts")
    op.drop_table("strategy_history")
    op.drop_table("reasoning_sessions")
