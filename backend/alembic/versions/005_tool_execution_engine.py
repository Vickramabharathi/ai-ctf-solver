"""tool_execution_engine_schema

Revision ID: 005_tool_execution_engine
Revises: 004_ai_classification_engine
Create Date: 2026-11-26 23:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "005_tool_execution_engine"
down_revision: Union[str, None] = "004_ai_classification_engine"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create tool_registry table
    op.create_table(
        "tool_registry",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("allowed_arguments", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("forbidden_arguments", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("required_files", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("output_parser", sa.String(length=100), nullable=False),
        sa.Column("execution_timeout", sa.Integer(), server_default="60", nullable=False),
        sa.Column("risk_level", sa.String(length=20), server_default="LOW", nullable=False),
        sa.Column("docker_image", sa.String(length=200), server_default="ctf-tool-sandbox:latest", nullable=False),
        sa.Column("network_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_tool_registry_id"), "tool_registry", ["id"], unique=False)
    op.create_index(op.f("ix_tool_registry_name"), "tool_registry", ["name"], unique=True)
    op.create_index(op.f("ix_tool_registry_category"), "tool_registry", ["category"], unique=False)

    # 2. Create execution_jobs table
    op.create_table(
        "execution_jobs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("workspace_id", sa.Integer(), nullable=True),
        sa.Column("tool_name", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="PENDING", nullable=False),
        sa.Column("requested_args", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("target_files", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("sanitized_command", sa.Text(), nullable=False),
        sa.Column("container_id", sa.String(length=128), nullable=True),
        sa.Column("timeout_seconds", sa.Integer(), server_default="60", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_execution_jobs_id"), "execution_jobs", ["id"], unique=False)
    op.create_index(op.f("ix_execution_jobs_challenge_id"), "execution_jobs", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_execution_jobs_workspace_id"), "execution_jobs", ["workspace_id"], unique=False)
    op.create_index(op.f("ix_execution_jobs_tool_name"), "execution_jobs", ["tool_name"], unique=False)
    op.create_index(op.f("ix_execution_jobs_status"), "execution_jobs", ["status"], unique=False)

    # 3. Create execution_history table
    op.create_table(
        "execution_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("tool_name", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("exit_code", sa.Integer(), server_default="0", nullable=False),
        sa.Column("duration_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("resource_usage", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("initiated_by", sa.String(length=50), server_default="AI_AGENT", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["execution_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_execution_history_id"), "execution_history", ["id"], unique=False)
    op.create_index(op.f("ix_execution_history_job_id"), "execution_history", ["job_id"], unique=False)
    op.create_index(op.f("ix_execution_history_challenge_id"), "execution_history", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_execution_history_tool_name"), "execution_history", ["tool_name"], unique=False)

    # 4. Create tool_results table
    op.create_table(
        "tool_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("tool_name", sa.String(length=100), nullable=False),
        sa.Column("version", sa.String(length=50), nullable=True),
        sa.Column("exit_code", sa.Integer(), server_default="0", nullable=False),
        sa.Column("stdout", sa.Text(), server_default="", nullable=False),
        sa.Column("stderr", sa.Text(), server_default="", nullable=False),
        sa.Column("parsed_results", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("recommendations", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("execution_time_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["execution_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_tool_results_id"), "tool_results", ["id"], unique=False)
    op.create_index(op.f("ix_tool_results_job_id"), "tool_results", ["job_id"], unique=False)
    op.create_index(op.f("ix_tool_results_tool_name"), "tool_results", ["tool_name"], unique=False)

    # 5. Create execution_logs table
    op.create_table(
        "execution_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("log_level", sa.String(length=20), server_default="INFO", nullable=False),
        sa.Column("source", sa.String(length=50), server_default="SANDBOX", nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["execution_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_execution_logs_id"), "execution_logs", ["id"], unique=False)
    op.create_index(op.f("ix_execution_logs_job_id"), "execution_logs", ["job_id"], unique=False)

    # 6. Create execution_metrics table
    op.create_table(
        "execution_metrics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("cpu_percent", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("memory_mb", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("memory_limit_mb", sa.Float(), server_default="512.0", nullable=False),
        sa.Column("disk_read_mb", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("disk_write_mb", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("network_rx_kb", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("network_tx_kb", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("duration_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["execution_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_execution_metrics_id"), "execution_metrics", ["id"], unique=False)
    op.create_index(op.f("ix_execution_metrics_job_id"), "execution_metrics", ["job_id"], unique=False)


def downgrade() -> None:
    op.drop_table("execution_metrics")
    op.drop_table("execution_logs")
    op.drop_table("tool_results")
    op.drop_table("execution_history")
    op.drop_table("execution_jobs")
    op.drop_table("tool_registry")
