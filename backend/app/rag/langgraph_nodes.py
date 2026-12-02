"""
============================================
LangGraph RAG & Self-Learning Memory Nodes (Phase 9)
============================================
Provides composable LangGraph workflow nodes:
1. memory_retrieval
2. memory_ranking
3. context_builder
4. knowledge_injection
5. memory_update
6. reflection_update
============================================
"""

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.rag.context_builder import ContextBuilderService
from app.rag.embeddings import EmbeddingService
from app.rag.ranking import RankingService
from app.rag.vector_store import VectorService
from app.schemas.memory import MemoryStoreRequest
from app.services.memory_services import MemoryService, ReflectionService


class RAGMemoryState(TypedDict):
    """State passed through the LangGraph RAG & Memory workflow."""

    challenge_id: int
    query: str
    category: str
    difficulty: str
    tools: list[str]
    top_k: int

    # Retrieval & Context
    raw_candidates: list[dict[str, Any]]
    ranked_memories: list[dict[str, Any]]
    context_text: str
    injected_knowledge: list[str]
    context_token_count: int

    # Post-solve memory persistence
    solved_summary: str | None
    reflection_payload: dict[str, Any] | None
    stored_memory_ids: list[int]


def build_rag_memory_graph(uow: AbstractUnitOfWork) -> Any:
    """
    Constructs and compiles the 6-node LangGraph RAG & Memory workflow:
    memory_retrieval -> memory_ranking -> context_builder -> knowledge_injection
    -> memory_update -> reflection_update
    """
    embeddings = EmbeddingService()
    vectors = VectorService()

    async def memory_retrieval(state: RAGMemoryState) -> dict[str, Any]:
        q_vec, _ = await embeddings.generate_embedding(state["query"])
        hits = await vectors.semantic_search(
            collection_name="all",
            query_embedding=q_vec,
            top_k=max(state.get("top_k", 5) * 2, 10),
        )
        candidates: list[dict[str, Any]] = []
        for hit in hits:
            rec = await uow.memory_records.get_by_uid(hit["id"])
            if rec and not rec.is_archived:
                candidates.append(
                    {
                        "id": rec.id,
                        "memory_uid": rec.memory_uid,
                        "memory_type": rec.memory_type,
                        "collection": hit["collection"],
                        "title": rec.title,
                        "content_summary": rec.content_summary,
                        "category": rec.category,
                        "difficulty": rec.difficulty,
                        "tools_used": rec.tools_used,
                        "success_rate": rec.success_rate,
                        "confidence_score": rec.confidence_score,
                        "quality_score": rec.quality_score,
                        "created_at": rec.created_at,
                        "similarity": hit["similarity"],
                    }
                )
        return {"raw_candidates": candidates}

    async def memory_ranking(state: RAGMemoryState) -> dict[str, Any]:
        ranked = RankingService.rank_candidates(
            state.get("raw_candidates", []),
            target_category=state.get("category", ""),
            target_difficulty=state.get("difficulty", ""),
            target_tools=state.get("tools", []),
        )[: state.get("top_k", 5)]
        return {"ranked_memories": ranked}

    async def context_builder(state: RAGMemoryState) -> dict[str, Any]:
        bundle = ContextBuilderService.build_context(state.get("ranked_memories", []))
        return {
            "context_text": bundle["context_text"],
            "context_token_count": bundle["token_count"],
        }

    async def knowledge_injection(state: RAGMemoryState) -> dict[str, Any]:
        kb_items = await uow.knowledge_base.list_by_domain(domain=state.get("category") or None, limit=5)
        injected = [
            f"{kb.title} ({kb.mitre_attack_id or kb.owasp_category or kb.domain}): {kb.summary}"
            for kb in kb_items
        ]
        combined_ctx = state.get("context_text", "")
        if injected:
            combined_ctx += "\n\n[Domain Knowledge]\n" + "\n".join(injected)
        return {
            "injected_knowledge": injected,
            "context_text": combined_ctx,
        }

    async def memory_update(state: RAGMemoryState) -> dict[str, Any]:
        stored_ids = list(state.get("stored_memory_ids", []))
        solved_summary = state.get("solved_summary")
        if solved_summary:
            mem_service = MemoryService(uow, embeddings, vectors)
            saved = await mem_service.store_memory(
                MemoryStoreRequest(
                    memory_type="challenge_memory",
                    title=f"Challenge #{state['challenge_id']} Verified Solution",
                    content_summary=solved_summary,
                    category=state.get("category", "Misc"),
                    difficulty=state.get("difficulty", "medium"),
                    tools_used=state.get("tools", []),
                    importance_score=0.9,
                    confidence_score=0.9,
                    success_rate=1.0,
                    source_type="LANGGRAPH_RAG",
                    source_id=state["challenge_id"],
                )
            )
            stored_ids.append(saved.id)
        return {"stored_memory_ids": stored_ids}

    async def reflection_update(state: RAGMemoryState) -> dict[str, Any]:
        stored_ids = list(state.get("stored_memory_ids", []))
        ref_data = state.get("reflection_payload")
        if ref_data:
            ref_service = ReflectionService(uow)
            saved = await ref_service.store_reflection_memory(
                title=ref_data.get("title", f"Challenge #{state['challenge_id']} Reflection"),
                category=state.get("category", "Misc"),
                failure_summary=ref_data.get("failure_summary", "Attempt failed."),
                lessons_learned=ref_data.get("lessons_learned", "Pivot strategy."),
                incorrect_assumptions=ref_data.get("incorrect_assumptions", []),
                improved_strategy=ref_data.get("improved_strategy", "Use alternative domain tool."),
                tools_used=state.get("tools", []),
            )
            stored_ids.append(saved.id)
        return {"stored_memory_ids": stored_ids}

    workflow = StateGraph(RAGMemoryState)
    workflow.add_node("memory_retrieval", memory_retrieval)
    workflow.add_node("memory_ranking", memory_ranking)
    workflow.add_node("context_builder", context_builder)
    workflow.add_node("knowledge_injection", knowledge_injection)
    workflow.add_node("memory_update", memory_update)
    workflow.add_node("reflection_update", reflection_update)

    workflow.add_edge(START, "memory_retrieval")
    workflow.add_edge("memory_retrieval", "memory_ranking")
    workflow.add_edge("memory_ranking", "context_builder")
    workflow.add_edge("context_builder", "knowledge_injection")
    workflow.add_edge("knowledge_injection", "memory_update")
    workflow.add_edge("memory_update", "reflection_update")
    workflow.add_edge("reflection_update", END)

    return workflow.compile()
