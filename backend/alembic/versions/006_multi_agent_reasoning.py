"""multi_agent_reasoning_schema

Revision ID: 006_multi_agent_reasoning
Revises: 005_tool_execution_engine
Create Date: 2026-12-02 09:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "006_multi_agent_reasoning"
down_revision: Union[str, None] = "005_tool_execution_engine"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create agent_sessions table
    op.create_table(
        "agent_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="PENDING", nullable=False),
        sa.Column("provider", sa.String(length=50), server_default="mock", nullable=False),
        sa.Column("model", sa.String(length=100), server_default="mock-model", nullable=False),
        sa.Column("active_agents", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("primary_domain", sa.String(length=60), server_default="Misc", nullable=False),
        sa.Column("final_confidence", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("total_tokens", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_latency_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("summary", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_agent_sessions_id"), "agent_sessions", ["id"], unique=False)
    op.create_index(op.f("ix_agent_sessions_challenge_id"), "agent_sessions", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_agent_sessions_status"), "agent_sessions", ["status"], unique=False)

    # 2. Create agent_reasoning table
    op.create_table(
        "agent_reasoning",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("agent_name", sa.String(length=80), nullable=False),
        sa.Column("domain", sa.String(length=60), nullable=False),
        sa.Column("confidence", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=False),
        sa.Column("supporting_evidence", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("recommended_tools", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("next_action", sa.Text(), server_default="", nullable=False),
        sa.Column("warnings", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("estimated_success", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("latency_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("tokens_used", sa.Integer(), server_default="0", nullable=False),
        sa.Column("raw_output", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["agent_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_agent_reasoning_id"), "agent_reasoning", ["id"], unique=False)
    op.create_index(op.f("ix_agent_reasoning_session_id"), "agent_reasoning", ["session_id"], unique=False)
    op.create_index(op.f("ix_agent_reasoning_agent_name"), "agent_reasoning", ["agent_name"], unique=False)

    # 3. Create agent_confidence table
    op.create_table(
        "agent_confidence",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("agent_name", sa.String(length=80), nullable=False),
        sa.Column("raw_confidence", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("calibrated_confidence", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("evidence_weight", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("tool_support_weight", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("is_selected", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["agent_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_agent_confidence_id"), "agent_confidence", ["id"], unique=False)
    op.create_index(op.f("ix_agent_confidence_session_id"), "agent_confidence", ["session_id"], unique=False)
    op.create_index(op.f("ix_agent_confidence_agent_name"), "agent_confidence", ["agent_name"], unique=False)

    # 4. Create agent_history table
    op.create_table(
        "agent_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("agent_name", sa.String(length=80), nullable=False),
        sa.Column("reasoning_summary", sa.Text(), nullable=False),
        sa.Column("mistakes_noted", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("confidence", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("successful_approaches", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("recommended_tools", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id"], ["agent_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_agent_history_id"), "agent_history", ["id"], unique=False)
    op.create_index(op.f("ix_agent_history_session_id"), "agent_history", ["session_id"], unique=False)
    op.create_index(op.f("ix_agent_history_challenge_id"), "agent_history", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_agent_history_agent_name"), "agent_history", ["agent_name"], unique=False)

    # 5. Create planner_history table
    op.create_table(
        "planner_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("steps", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("tool_order", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("execution_priority", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("fallback_strategies", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("estimated_time_minutes", sa.Integer(), server_default="15", nullable=False),
        sa.Column("estimated_complexity", sa.String(length=30), server_default="MEDIUM", nullable=False),
        sa.Column("safety_boundary", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id"], ["agent_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_planner_history_id"), "planner_history", ["id"], unique=False)
    op.create_index(op.f("ix_planner_history_session_id"), "planner_history", ["session_id"], unique=False)
    op.create_index(op.f("ix_planner_history_challenge_id"), "planner_history", ["challenge_id"], unique=False)

    # 6. Create judge_decisions table
    op.create_table(
        "judge_decisions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("selected_agent", sa.String(length=80), nullable=False),
        sa.Column("selected_domain", sa.String(length=60), nullable=False),
        sa.Column("final_confidence", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("comparison_matrix", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("conflict_resolution", sa.Text(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("alternative_agents", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id"], ["agent_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_judge_decisions_id"), "judge_decisions", ["id"], unique=False)
    op.create_index(op.f("ix_judge_decisions_session_id"), "judge_decisions", ["session_id"], unique=False)
    op.create_index(op.f("ix_judge_decisions_challenge_id"), "judge_decisions", ["challenge_id"], unique=False)


def downgrade() -> None:
    op.drop_table("judge_decisions")
    op.drop_table("planner_history")
    op.drop_table("agent_history")
    op.drop_table("agent_confidence")
    op.drop_table("agent_reasoning")
    op.drop_table("agent_sessions")
