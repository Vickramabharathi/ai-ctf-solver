"""
============================================
Memory Quality & Lifecycle Validator (Phase 9)
============================================
Handles duplicate detection, low-quality filtering, contradiction detection,
and concise summary compression.
============================================
"""

import hashlib
from typing import Any

from app.core.config import settings
from app.memory.security import MemorySecurityService


class MemoryQualityValidator:
    """Validates, deduplicates, compresses, and checks contradictions on memories."""

    @staticmethod
    def compute_content_hash(memory_type: str, title: str, content_summary: str) -> str:
        raw = f"{memory_type.lower()}|{title.strip().lower()}|{content_summary.strip().lower()}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def calculate_quality_score(
        content_summary: str,
        confidence_score: float,
        importance_score: float,
    ) -> float:
        length_factor = min(1.0, len(content_summary.strip()) / 80.0)
        score = (0.40 * confidence_score) + (0.35 * importance_score) + (0.25 * length_factor)
        return round(min(1.0, max(0.0, score)), 3)

    @classmethod
    def validate_and_compress(
        cls,
        content_summary: str,
        confidence_score: float,
        importance_score: float,
        max_chars: int = 800,
    ) -> tuple[str, float, bool]:
        """
        Strips CoT, compresses verbose outputs, and computes quality score.
        Returns (compressed_summary, quality_score, is_compressed).
        """
        clean = MemorySecurityService.strip_or_reject_cot(content_summary)
        if len(clean) < 10:
            raise ValueError("Memory content_summary is too short to provide useful context.")

        is_compressed = False
        if len(clean) > max_chars:
            clean = clean[: max_chars - 3].rstrip() + "..."
            is_compressed = True

        quality = cls.calculate_quality_score(clean, confidence_score, importance_score)
        if quality < settings.MEMORY_MIN_QUALITY_SCORE:
            raise ValueError(
                f"Low quality memory filtered out (quality={quality:.2f} < {settings.MEMORY_MIN_QUALITY_SCORE})."
            )
        return clean, quality, is_compressed

    @staticmethod
    def detect_contradiction(
        new_memory_type: str,
        new_success_rate: float,
        existing_records: list[dict[str, Any]],
    ) -> str | None:
        """
        Detects if a newly stored strategy/tool outcome strongly contradicts
        existing high-similarity experiences (e.g. success_rate 1.0 vs 0.0).
        """
        for rec in existing_records:
            prev_rate = float(rec.get("success_rate", 0.5))
            if abs(new_success_rate - prev_rate) >= 0.8 and rec.get("similarity", 0.0) >= 0.80:
                return (
                    f"Contradiction detected with memory '{rec.get('title')}': "
                    f"prior success_rate={prev_rate:.2f} vs new={new_success_rate:.2f}."
                )
        return None
