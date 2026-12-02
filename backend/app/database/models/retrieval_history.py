"""
============================================
RetrievalHistory ORM Model (Phase 9)
============================================
Logs RAG semantic searches, retrieved document counts, similarity scores,
context window sizes, and retrieval latency.
============================================
"""

from typing import Any

from sqlalchemy import JSON, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class RetrievalHistory(Base, TimestampMixin):
    """
    RetrievalHistory tracks every RAG lookup for observability and hit-rate metrics.
    """

    __tablename__ = "retrieval_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    collection_name: Mapped[str] = mapped_column(String(64), default="all", nullable=False)
    top_k: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    results_returned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_similarity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    context_token_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retrieval_latency_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    retrieved_memory_ids: Mapped[list[int]] = mapped_column(JSON, default=list, nullable=False)
    ranking_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
