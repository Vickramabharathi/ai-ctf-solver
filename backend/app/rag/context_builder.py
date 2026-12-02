"""
============================================
Context Builder Service (Phase 9)
============================================
Assembles ranked memories and knowledge items into a bounded,
prompt-injection-sanitized context window ready for LLM injection.
============================================
"""

from typing import Any

from app.ai.accounting.token_counter import TokenCounter
from app.memory.security import MemorySecurityService


class ContextBuilderService:
    """Formats retrieved RAG memories safely within token budgets."""

    @staticmethod
    def build_context(
        ranked_memories: list[dict[str, Any]],
        max_tokens: int = 1200,
    ) -> dict[str, Any]:
        """
        Filters low-quality entries, sanitizes against indirect prompt injection,
        and packs top memories into a compact LLM context string.
        """
        sections: list[str] = []
        included_ids: list[int] = []
        total_tokens = 0
        quality_sum = 0.0

        for mem in ranked_memories:
            if mem.get("quality_score", 1.0) < 0.25:
                continue

            safe_title = MemorySecurityService.sanitize_retrieved_document(str(mem.get("title", "")))
            safe_summary = MemorySecurityService.sanitize_retrieved_document(
                str(mem.get("content_summary", ""))
            )
            m_type = mem.get("memory_type", "memory")
            rank = mem.get("rank_score", 0.0)
            tools = ", ".join(mem.get("tools_used", []))

            block = (
                f"[{m_type} | rank={rank:.2f} | tools={tools or 'none'}]\n"
                f"Title: {safe_title}\n"
                f"Summary: {safe_summary}\n"
            )
            block_tokens = TokenCounter.count_tokens(block)
            if total_tokens + block_tokens > max_tokens and sections:
                break

            sections.append(block)
            if mem.get("id") is not None:
                included_ids.append(int(mem["id"]))
            total_tokens += block_tokens
            quality_sum += float(mem.get("rank_score", 0.5))

        context_text = "\n---\n".join(sections) if sections else "No relevant prior memories found."
        context_quality = round(quality_sum / len(sections), 3) if sections else 0.0

        return {
            "context_text": context_text,
            "included_memory_ids": included_ids,
            "included_count": len(sections),
            "token_count": total_tokens,
            "context_quality_score": context_quality,
        }
