"""
============================================
PromptHistory ORM Model
============================================
Stores full prompt inputs, system prompts, versioning, and raw LLM responses
for strict auditability, reproducibility, and safety monitoring.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.ai_job import AIJob


class PromptHistory(Base, TimestampMixin):
    """
    PromptHistory records the exact prompts executed during an AI job.
    """

    __tablename__ = "prompt_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ai_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    prompt_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    prompt_version: Mapped[str] = mapped_column(String(20), default="1.0.0", nullable=False)
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    user_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    response_text: Mapped[str] = mapped_column(Text, nullable=False)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)

    # Relationships
    job: Mapped["AIJob"] = relationship("AIJob", back_populates="prompt_history")
