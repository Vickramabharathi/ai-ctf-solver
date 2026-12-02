"""
============================================
Multi-Factor Memory Ranking Service (Phase 9)
============================================
Ranks retrieved memories using:
1. Semantic Similarity (35%)
2. Challenge Category Match (18%)
3. Difficulty Match (7%)
4. Success Rate (15%)
5. Confidence Score (10%)
6. Recency (8%)
7. Tool Similarity (7%)
============================================
"""

from datetime import UTC, datetime
from typing import Any


class RankingService:
    """Computes composite relevance scores for candidate RAG memories."""

    @staticmethod
    def _jaccard_similarity(list_a: list[str], list_b: list[str]) -> float:
        set_a = {x.lower().strip() for x in list_a if x}
        set_b = {x.lower().strip() for x in list_b if x}
        if not set_a or not set_b:
            return 0.0
        return len(set_a & set_b) / len(set_a | set_b)

    @staticmethod
    def _recency_score(created_at: datetime | None) -> float:
        if not created_at:
            return 0.8
        now = datetime.now(UTC)
        dt = created_at if created_at.tzinfo else created_at.replace(tzinfo=UTC)
        age_days = max(0.0, (now - dt).total_seconds() / 86400.0)
        return round(1.0 / (1.0 + (age_days / 30.0)), 4)

    @classmethod
    def rank_candidates(
        cls,
        candidates: list[dict[str, Any]],
        target_category: str = "",
        target_difficulty: str = "",
        target_tools: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Scores and sorts candidate memories descending by composite rank."""
        t_cat = target_category.lower().strip()
        t_diff = target_difficulty.lower().strip()
        t_tools = target_tools or []

        ranked: list[dict[str, Any]] = []
        for cand in candidates:
            sem_sim = float(cand.get("similarity", 0.0))
            cat = str(cand.get("category", "")).lower().strip()
            diff = str(cand.get("difficulty", "")).lower().strip()
            success_rate = float(cand.get("success_rate", 0.5))
            confidence = float(cand.get("confidence_score", 0.5))
            tools = list(cand.get("tools_used", []))
            created_at = cand.get("created_at")

            cat_match = 1.0 if (t_cat and cat == t_cat) else (0.5 if (t_cat and t_cat in cat) else 0.0)
            diff_match = 1.0 if (t_diff and diff == t_diff) else 0.2
            recency = cls._recency_score(created_at)
            tool_sim = cls._jaccard_similarity(t_tools, tools)

            rank_score = (
                (0.35 * sem_sim)
                + (0.18 * cat_match)
                + (0.07 * diff_match)
                + (0.15 * success_rate)
                + (0.10 * confidence)
                + (0.08 * recency)
                + (0.07 * tool_sim)
            )
            enriched = dict(cand)
            enriched["rank_score"] = round(min(1.0, max(0.0, rank_score)), 4)
            enriched["ranking_breakdown"] = {
                "semantic_similarity": round(sem_sim, 4),
                "category_match": cat_match,
                "difficulty_match": diff_match,
                "success_rate": success_rate,
                "confidence": confidence,
                "recency": recency,
                "tool_similarity": round(tool_sim, 4),
            }
            ranked.append(enriched)

        ranked.sort(key=lambda x: x["rank_score"], reverse=True)
        return ranked
