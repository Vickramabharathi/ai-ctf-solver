"""
============================================
EmbeddingModelRecord ORM Model (Phase 9)
============================================
Tracks configured embedding providers, dimensions, and latency telemetry.
============================================
"""

from sqlalchemy import Boolean, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class EmbeddingModelRecord(Base, TimestampMixin):
    """
    EmbeddingModelRecord tracks embedding providers and usage benchmarks.
    """

    __tablename__ = "embedding_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    provider: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    model_name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    dimension: Mapped[int] = mapped_column(Integer, default=384, nullable=False)
    total_embeddings_generated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_latency_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
