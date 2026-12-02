"""memory_and_rag_schema

Revision ID: 008_memory_and_rag
Revises: 007_self_correcting_reasoning
Create Date: 2026-12-02 10:15:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "008_memory_and_rag"
down_revision: Union[str, None] = "007_self_correcting_reasoning"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. memory_records
    op.create_table(
        "memory_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("memory_uid", sa.String(length=64), nullable=False),
        sa.Column("memory_type", sa.String(length=50), nullable=False),
        sa.Column("collection_name", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content_summary", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=60), server_default="Misc", nullable=False),
        sa.Column("difficulty", sa.String(length=30), server_default="medium", nullable=False),
        sa.Column("tags", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("tools_used", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("metadata_json", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("encrypted_sensitive_metadata", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("importance_score", sa.Float(), server_default="0.5", nullable=False),
        sa.Column("confidence_score", sa.Float(), server_default="0.7", nullable=False),
        sa.Column("success_rate", sa.Float(), server_default="1.0", nullable=False),
        sa.Column("quality_score", sa.Float(), server_default="0.8", nullable=False),
        sa.Column("retrieval_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("source_type", sa.String(length=50), server_default="SYSTEM", nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=True),
        sa.Column("owner_id", sa.Integer(), nullable=True),
        sa.Column("is_archived", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_compressed", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_memory_records_id"), "memory_records", ["id"], unique=False)
    op.create_index(op.f("ix_memory_records_memory_uid"), "memory_records", ["memory_uid"], unique=True)
    op.create_index(op.f("ix_memory_records_memory_type"), "memory_records", ["memory_type"], unique=False)
    op.create_index(op.f("ix_memory_records_content_hash"), "memory_records", ["content_hash"], unique=False)
    op.create_index(op.f("ix_memory_records_category"), "memory_records", ["category"], unique=False)

    # 2. memory_versions
    op.create_table(
        "memory_versions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("memory_id", sa.Integer(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("content_summary", sa.Text(), nullable=False),
        sa.Column("metadata_snapshot", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("confidence_score", sa.Float(), server_default="0.7", nullable=False),
        sa.Column("change_reason", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["memory_id"], ["memory_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_memory_versions_id"), "memory_versions", ["id"], unique=False)
    op.create_index(op.f("ix_memory_versions_memory_id"), "memory_versions", ["memory_id"], unique=False)

    # 3. embedding_models
    op.create_table(
        "embedding_models",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=60), nullable=False),
        sa.Column("model_name", sa.String(length=120), nullable=False),
        sa.Column("dimension", sa.Integer(), server_default="384", nullable=False),
        sa.Column("total_embeddings_generated", sa.Integer(), server_default="0", nullable=False),
        sa.Column("avg_latency_ms", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_embedding_models_id"), "embedding_models", ["id"], unique=False)
    op.create_index(op.f("ix_embedding_models_model_name"), "embedding_models", ["model_name"], unique=True)

    # 4. retrieval_history
    op.create_table(
        "retrieval_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=True),
        sa.Column("query_text", sa.Text(), nullable=False),
        sa.Column("collection_name", sa.String(length=64), server_default="all", nullable=False),
        sa.Column("top_k", sa.Integer(), server_default="5", nullable=False),
        sa.Column("results_returned", sa.Integer(), server_default="0", nullable=False),
        sa.Column("avg_similarity", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("context_token_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("retrieval_latency_ms", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("retrieved_memory_ids", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("ranking_metadata", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_retrieval_history_id"), "retrieval_history", ["id"], unique=False)

    # 5. knowledge_base
    op.create_table(
        "knowledge_base",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("domain", sa.String(length=60), nullable=False),
        sa.Column("technique_type", sa.String(length=80), nullable=False),
        sa.Column("mitre_attack_id", sa.String(length=40), nullable=True),
        sa.Column("owasp_category", sa.String(length=80), nullable=True),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("command_references", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("tags", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("memory_record_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["memory_record_id"], ["memory_records.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_knowledge_base_id"), "knowledge_base", ["id"], unique=False)
    op.create_index(op.f("ix_knowledge_base_domain"), "knowledge_base", ["domain"], unique=False)

    # 6. memory_feedback
    op.create_table(
        "memory_feedback",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("memory_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("helpful", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("rating", sa.Float(), server_default="1.0", nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["memory_id"], ["memory_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_memory_feedback_id"), "memory_feedback", ["id"], unique=False)
    op.create_index(op.f("ix_memory_feedback_memory_id"), "memory_feedback", ["memory_id"], unique=False)


def downgrade() -> None:
    op.drop_table("memory_feedback")
    op.drop_table("knowledge_base")
    op.drop_table("retrieval_history")
    op.drop_table("embedding_models")
    op.drop_table("memory_versions")
    op.drop_table("memory_records")
