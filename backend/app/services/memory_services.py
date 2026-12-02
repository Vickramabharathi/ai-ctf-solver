"""
============================================
Memory, Retrieval, Knowledge, Reflection & Cleanup Services (Phase 9)
============================================
Clean Architecture services governing:
- MemoryService
- RetrievalService
- KnowledgeService
- ReflectionService
- MemoryCleanupService
============================================
"""

import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import HTTPException, status

from app.core.config import settings
from app.database.models.memory_record import MemoryRecord
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.memory.quality import MemoryQualityValidator
from app.memory.security import MemorySecurityService
from app.rag.context_builder import ContextBuilderService
from app.rag.embeddings import EmbeddingService
from app.rag.ranking import RankingService
from app.rag.vector_store import VectorService
from app.schemas.memory import (
    VALID_MEMORY_TYPES,
    KnowledgeCreateRequest,
    KnowledgeEntryResponse,
    MemoryRecordResponse,
    MemoryStatisticsResponse,
    MemoryStoreRequest,
    MemoryUpdateRequest,
    MemoryVersionResponse,
    RAGQueryRequest,
    RAGQueryResponse,
    RankedMemoryHit,
)

COLLECTION_MAP: dict[str, str] = {
    "challenge_memory": "challenge_memory",
    "evidence_memory": "challenge_memory",
    "strategy_memory": "strategy_memory",
    "reflection_memory": "reflection_memory",
    "knowledge_memory": "knowledge_memory",
    "tool_memory": "tool_memory",
    "learning_memory": "learning_memory",
}


class MemoryService:
    """Manages CRUD, versioning, deduplication, encryption, and auditing for memories."""

    def __init__(
        self,
        uow: AbstractUnitOfWork,
        embedding_service: EmbeddingService | None = None,
        vector_service: VectorService | None = None,
    ):
        self.uow = uow
        self.embeddings = embedding_service or EmbeddingService()
        self.vectors = vector_service or VectorService()

    async def _to_response(
        self,
        record: MemoryRecord,
        deduplicated: bool = False,
        contradiction_warning: str | None = None,
    ) -> MemoryRecordResponse:
        versions = await self.uow.memory_versions.get_by_memory_id(record.id)
        return MemoryRecordResponse(
            id=record.id,
            memory_uid=record.memory_uid,
            memory_type=record.memory_type,
            collection_name=record.collection_name,
            title=record.title,
            content_summary=record.content_summary,
            category=record.category,
            difficulty=record.difficulty,
            tags=list(record.tags or []),
            tools_used=list(record.tools_used or []),
            metadata_json=dict(record.metadata_json or {}),
            version=record.version,
            importance_score=record.importance_score,
            confidence_score=record.confidence_score,
            success_rate=record.success_rate,
            quality_score=record.quality_score,
            retrieval_count=record.retrieval_count,
            source_type=record.source_type,
            source_id=record.source_id,
            is_archived=record.is_archived,
            is_compressed=record.is_compressed,
            expires_at=record.expires_at,
            created_at=record.created_at,
            deduplicated=deduplicated,
            contradiction_warning=contradiction_warning,
            versions=[MemoryVersionResponse.model_validate(v) for v in versions],
        )

    async def _track_embedding_metrics(self, latency_ms: float) -> None:
        model_rec = await self.uow.embedding_models.get_by_model_name(self.embeddings.model_name)
        if not model_rec:
            await self.uow.embedding_models.create(
                provider=self.embeddings.provider_name,
                model_name=self.embeddings.model_name,
                dimension=self.embeddings.provider.dimension,
                total_embeddings_generated=1,
                avg_latency_ms=latency_ms,
                is_active=True,
            )
        else:
            n = model_rec.total_embeddings_generated
            new_avg = round(((model_rec.avg_latency_ms * n) + latency_ms) / (n + 1), 3)
            await self.uow.embedding_models.update(
                model_rec,
                total_embeddings_generated=n + 1,
                avg_latency_ms=new_avg,
            )

    async def store_memory(
        self,
        request: MemoryStoreRequest,
        owner_id: int | None = None,
    ) -> MemoryRecordResponse:
        if request.memory_type not in VALID_MEMORY_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid memory_type '{request.memory_type}'. Must be one of {sorted(VALID_MEMORY_TYPES)}",
            )

        try:
            clean_summary, quality_score, is_compressed = MemoryQualityValidator.validate_and_compress(
                content_summary=request.content_summary,
                confidence_score=request.confidence_score,
                importance_score=request.importance_score,
            )
        except ValueError as err:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err)) from err

        collection_name = COLLECTION_MAP[request.memory_type]
        content_hash = MemoryQualityValidator.compute_content_hash(
            request.memory_type, request.title, clean_summary
        )

        # Generate validated embedding vector
        embed_text = f"{request.title} {request.category} {' '.join(request.tags)} {clean_summary}"
        vector, embed_latency = await self.embeddings.generate_embedding(embed_text)
        await self._track_embedding_metrics(embed_latency)

        # 1. Exact duplicate or high semantic similarity check
        existing = await self.uow.memory_records.get_by_content_hash(content_hash)
        contradiction_warning: str | None = None

        if not existing:
            sim_hits = await self.vectors.semantic_search(
                collection_name=collection_name,
                query_embedding=vector,
                top_k=3,
            )
            contradiction_warning = MemoryQualityValidator.detect_contradiction(
                request.memory_type,
                request.success_rate,
                [
                    {
                        "title": h.get("metadata", {}).get("title", ""),
                        "success_rate": h.get("metadata", {}).get("success_rate", 0.5),
                        "similarity": h.get("similarity", 0.0),
                    }
                    for h in sim_hits
                ],
            )
            for h in sim_hits:
                if (
                    h.get("similarity", 0.0) >= settings.MEMORY_DEDUP_SIMILARITY_THRESHOLD
                    and h.get("metadata", {}).get("memory_type") == request.memory_type
                    and h.get("metadata", {}).get("title", "").lower() == request.title.lower()
                ):
                    existing = await self.uow.memory_records.get_by_uid(h["id"])
                    break

        public_meta, encrypted_blob = MemorySecurityService.split_and_encrypt_metadata(request.metadata)

        if existing:
            # Merge & increment version instead of creating duplicate row
            new_ver = existing.version + 1
            merged_conf = round((existing.confidence_score + request.confidence_score) / 2.0, 3)
            await self.uow.memory_records.update(
                existing,
                content_summary=clean_summary,
                confidence_score=merged_conf,
                importance_score=max(existing.importance_score, request.importance_score),
                success_rate=round((existing.success_rate + request.success_rate) / 2.0, 3),
                quality_score=quality_score,
                version=new_ver,
                metadata_json={**existing.metadata_json, **public_meta},
                encrypted_sensitive_metadata=encrypted_blob or existing.encrypted_sensitive_metadata,
                is_compressed=existing.is_compressed or is_compressed,
            )
            await self.uow.memory_versions.create(
                memory_id=existing.id,
                version_number=new_ver,
                content_summary=clean_summary,
                metadata_snapshot=public_meta,
                confidence_score=merged_conf,
                change_reason="Deduplicated merge update",
            )
            await self.vectors.index_memory(
                collection_name=existing.collection_name,
                memory_uid=existing.memory_uid,
                embedding=vector,
                document=clean_summary,
                metadata={
                    "db_id": existing.id,
                    "memory_type": existing.memory_type,
                    "title": existing.title,
                    "category": existing.category,
                    "difficulty": existing.difficulty,
                    "success_rate": existing.success_rate,
                    "confidence_score": existing.confidence_score,
                },
            )
            await self.uow.commit()
            return await self._to_response(
                existing,
                deduplicated=True,
                contradiction_warning=contradiction_warning,
            )

        # Create fresh versioned MemoryRecord
        uid = f"mem-{uuid.uuid4().hex[:12]}"
        ttl_days = request.ttl_days or settings.MEMORY_DEFAULT_TTL_DAYS
        expires_at = datetime.now(UTC) + timedelta(days=ttl_days)

        record = await self.uow.memory_records.create(
            memory_uid=uid,
            memory_type=request.memory_type,
            collection_name=collection_name,
            title=request.title,
            content_summary=clean_summary,
            content_hash=content_hash,
            category=request.category,
            difficulty=request.difficulty,
            tags=request.tags,
            tools_used=request.tools_used,
            metadata_json=public_meta,
            encrypted_sensitive_metadata=encrypted_blob,
            version=1,
            importance_score=request.importance_score,
            confidence_score=request.confidence_score,
            success_rate=request.success_rate,
            quality_score=quality_score,
            source_type=request.source_type,
            source_id=request.source_id,
            owner_id=owner_id,
            is_compressed=is_compressed,
            expires_at=expires_at,
        )
        await self.uow.memory_versions.create(
            memory_id=record.id,
            version_number=1,
            content_summary=clean_summary,
            metadata_snapshot=public_meta,
            confidence_score=request.confidence_score,
            change_reason="Initial creation",
        )
        await self.vectors.index_memory(
            collection_name=collection_name,
            memory_uid=uid,
            embedding=vector,
            document=clean_summary,
            metadata={
                "db_id": record.id,
                "memory_type": request.memory_type,
                "title": request.title,
                "category": request.category,
                "difficulty": request.difficulty,
                "success_rate": request.success_rate,
                "confidence_score": request.confidence_score,
            },
        )
        await self.uow.audit_logs.create(
            user_id=owner_id,
            action="MEMORY_STORE",
            resource=f"memory_record:{record.id}",
            details={"memory_type": request.memory_type, "title": request.title},
            status="success",
        )
        await self.uow.commit()

        return await self._to_response(
            record,
            contradiction_warning=contradiction_warning,
        )

    async def get_memory(self, memory_id: int) -> MemoryRecordResponse:
        record = await self.uow.memory_records.get_by_id(memory_id)
        if not record:
            raise HTTPException(status_code=404, detail=f"Memory {memory_id} not found")
        return await self._to_response(record)

    async def update_memory(
        self,
        memory_id: int,
        request: MemoryUpdateRequest,
        actor_id: int | None = None,
    ) -> MemoryRecordResponse:
        record = await self.uow.memory_records.get_by_id(memory_id)
        if not record:
            raise HTTPException(status_code=404, detail=f"Memory {memory_id} not found")

        updates: dict[str, Any] = {}
        if request.title is not None:
            updates["title"] = request.title
        if request.content_summary is not None:
            clean, qual, is_comp = MemoryQualityValidator.validate_and_compress(
                request.content_summary,
                request.confidence_score or record.confidence_score,
                request.importance_score or record.importance_score,
            )
            updates["content_summary"] = clean
            updates["quality_score"] = qual
            updates["is_compressed"] = is_comp or record.is_compressed
        if request.tags is not None:
            updates["tags"] = request.tags
        if request.tools_used is not None:
            updates["tools_used"] = request.tools_used
        if request.metadata is not None:
            pub, enc = MemorySecurityService.split_and_encrypt_metadata(request.metadata)
            updates["metadata_json"] = {**record.metadata_json, **pub}
            if enc:
                updates["encrypted_sensitive_metadata"] = enc
        if request.importance_score is not None:
            updates["importance_score"] = request.importance_score
        if request.confidence_score is not None:
            updates["confidence_score"] = request.confidence_score
        if request.success_rate is not None:
            updates["success_rate"] = request.success_rate
        if request.is_archived is not None:
            updates["is_archived"] = request.is_archived

        new_ver = record.version + 1
        updates["version"] = new_ver
        await self.uow.memory_records.update(record, **updates)
        await self.uow.memory_versions.create(
            memory_id=record.id,
            version_number=new_ver,
            content_summary=record.content_summary,
            metadata_snapshot=record.metadata_json,
            confidence_score=record.confidence_score,
            change_reason=request.change_reason,
        )

        # Refresh vector index
        embed_text = f"{record.title} {record.category} {' '.join(record.tags)} {record.content_summary}"
        vec, _ = await self.embeddings.generate_embedding(embed_text)
        await self.vectors.index_memory(
            collection_name=record.collection_name,
            memory_uid=record.memory_uid,
            embedding=vec,
            document=record.content_summary,
            metadata={
                "db_id": record.id,
                "memory_type": record.memory_type,
                "title": record.title,
                "category": record.category,
                "difficulty": record.difficulty,
                "success_rate": record.success_rate,
                "confidence_score": record.confidence_score,
            },
        )
        await self.uow.audit_logs.create(
            user_id=actor_id,
            action="MEMORY_UPDATE",
            resource=f"memory_record:{record.id}",
            details={"version": new_ver, "reason": request.change_reason},
            status="success",
        )
        await self.uow.commit()
        return await self._to_response(record)

    async def delete_memory(self, memory_id: int, actor_id: int | None = None) -> dict[str, str]:
        record = await self.uow.memory_records.get_by_id(memory_id)
        if not record:
            raise HTTPException(status_code=404, detail=f"Memory {memory_id} not found")
        await self.vectors.remove_memory(record.collection_name, record.memory_uid)
        await self.uow.memory_records.delete(record)
        await self.uow.audit_logs.create(
            user_id=actor_id,
            action="MEMORY_DELETE",
            resource=f"memory_record:{memory_id}",
            details={"memory_uid": record.memory_uid},
            status="success",
        )
        await self.uow.commit()
        return {"status": "deleted", "memory_id": str(memory_id)}

    async def get_statistics(self) -> MemoryStatisticsResponse:
        all_records = await self.uow.memory_records.list(limit=1000)
        active = [r for r in all_records if not r.is_archived]
        archived = [r for r in all_records if r.is_archived]
        by_type: dict[str, int] = {}
        for r in active:
            by_type[r.memory_type] = by_type.get(r.memory_type, 0) + 1

        retrievals = await self.uow.retrieval_history.list_recent(limit=100)
        avg_ret_lat = (
            round(sum(r.retrieval_latency_ms for r in retrievals) / len(retrievals), 3)
            if retrievals
            else 0.0
        )
        avg_sim = (
            round(sum(r.avg_similarity for r in retrievals) / len(retrievals), 4)
            if retrievals
            else 0.0
        )
        hits_nonzero = sum(1 for r in retrievals if r.results_returned > 0)
        hit_rate = round(hits_nonzero / len(retrievals), 3) if retrievals else 0.0

        emb_models = await self.uow.embedding_models.list(limit=20)
        avg_emb_lat = (
            round(sum(m.avg_latency_ms for m in emb_models) / len(emb_models), 3)
            if emb_models
            else 0.0
        )

        vec_count = await self.vectors.count_vectors("all")
        kb_entries = await self.uow.knowledge_base.list_by_domain(limit=500)

        return MemoryStatisticsResponse(
            total_memories=len(all_records),
            active_memories=len(active),
            archived_memories=len(archived),
            total_vectors_indexed=vec_count,
            memories_by_type=by_type,
            total_retrievals=len(retrievals),
            avg_retrieval_latency_ms=avg_ret_lat,
            avg_embedding_latency_ms=avg_emb_lat,
            avg_top_k_similarity=avg_sim,
            memory_hit_rate=hit_rate,
            embedding_provider=self.embeddings.provider_name,
            embedding_model=self.embeddings.model_name,
            vector_backend=self.vectors.store.backend_name,
            knowledge_entries_count=len(kb_entries),
        )


class RetrievalService:
    """Executes the full RAG pipeline: Embed -> Vector Search -> Rank -> Build Context -> Audit."""

    def __init__(
        self,
        uow: AbstractUnitOfWork,
        embedding_service: EmbeddingService | None = None,
        vector_service: VectorService | None = None,
    ):
        self.uow = uow
        self.embeddings = embedding_service or EmbeddingService()
        self.vectors = vector_service or VectorService()

    async def query_rag(self, request: RAGQueryRequest) -> RAGQueryResponse:
        total_start = time.perf_counter()

        # 1. Generate embedding
        q_vec, emb_ms = await self.embeddings.generate_embedding(request.query)

        # 2. Vector semantic search across target collection(s)
        raw_hits = await self.vectors.semantic_search(
            collection_name=request.collection_name,
            query_embedding=q_vec,
            top_k=max(request.top_k * 2, 10),
        )

        # 3. Hydrate DB MemoryRecords (filter archived / expired)
        enriched_candidates: list[dict[str, Any]] = []
        db_records_by_uid: dict[str, MemoryRecord] = {}
        for hit in raw_hits:
            uid = hit["id"]
            rec = await self.uow.memory_records.get_by_uid(uid)
            if not rec or rec.is_archived:
                continue
            db_records_by_uid[uid] = rec
            enriched_candidates.append(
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

        # 4. Multi-factor ranking
        ranked = RankingService.rank_candidates(
            enriched_candidates,
            target_category=request.category,
            target_difficulty=request.difficulty,
            target_tools=request.tools,
        )[: request.top_k]

        # Increment retrieval counters
        for item in ranked:
            rec = db_records_by_uid.get(item["memory_uid"])
            if rec:
                await self.uow.memory_records.update(
                    rec, retrieval_count=rec.retrieval_count + 1
                )

        # 5. Build bounded, injection-safe LLM context window
        ctx_bundle = ContextBuilderService.build_context(
            ranked,
            max_tokens=request.max_context_tokens,
        )

        ret_ms = round((time.perf_counter() - total_start) * 1000, 3)
        avg_sim = (
            round(sum(item["similarity"] for item in ranked) / len(ranked), 4)
            if ranked
            else 0.0
        )

        # 6. Persist RetrievalHistory telemetry
        await self.uow.retrieval_history.create(
            challenge_id=request.challenge_id,
            query_text=request.query[:1000],
            collection_name=request.collection_name,
            top_k=request.top_k,
            results_returned=len(ranked),
            avg_similarity=avg_sim,
            context_token_count=ctx_bundle["token_count"],
            retrieval_latency_ms=ret_ms,
            retrieved_memory_ids=ctx_bundle["included_memory_ids"],
            ranking_metadata={"context_quality_score": ctx_bundle["context_quality_score"]},
        )
        await self.uow.commit()

        return RAGQueryResponse(
            query=request.query,
            collection_name=request.collection_name,
            results=[RankedMemoryHit.model_validate(item) for item in ranked],
            context_text=ctx_bundle["context_text"],
            included_count=ctx_bundle["included_count"],
            context_token_count=ctx_bundle["token_count"],
            context_quality_score=ctx_bundle["context_quality_score"],
            embedding_latency_ms=emb_ms,
            retrieval_latency_ms=ret_ms,
            avg_top_k_similarity=avg_sim,
        )


class KnowledgeService:
    """Manages structured cybersecurity knowledge (MITRE ATT&CK, OWASP, CTF patterns)."""

    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow
        self.memory_service = MemoryService(uow)

    async def add_knowledge(
        self,
        request: KnowledgeCreateRequest,
        owner_id: int | None = None,
    ) -> KnowledgeEntryResponse:
        mem_resp = await self.memory_service.store_memory(
            MemoryStoreRequest(
                memory_type="knowledge_memory",
                title=request.title,
                content_summary=request.summary,
                category=request.domain,
                tags=request.tags,
                tools_used=request.command_references,
                metadata={
                    "technique_type": request.technique_type,
                    "mitre_attack_id": request.mitre_attack_id,
                    "owasp_category": request.owasp_category,
                },
                importance_score=0.9,
                confidence_score=0.95,
                source_type="KNOWLEDGE_BASE",
            ),
            owner_id=owner_id,
        )
        entry = await self.uow.knowledge_base.create(
            title=request.title,
            domain=request.domain,
            technique_type=request.technique_type,
            mitre_attack_id=request.mitre_attack_id,
            owasp_category=request.owasp_category,
            summary=request.summary,
            command_references=request.command_references,
            tags=request.tags,
            memory_record_id=mem_resp.id,
        )
        await self.uow.commit()
        return KnowledgeEntryResponse.model_validate(entry)

    async def list_knowledge(self, domain: str | None = None) -> list[KnowledgeEntryResponse]:
        items = await self.uow.knowledge_base.list_by_domain(domain=domain)
        return [KnowledgeEntryResponse.model_validate(i) for i in items]


class ReflectionService:
    """Extracts and persists concise post-challenge/post-failure reflections into reflection_memory."""

    def __init__(self, uow: AbstractUnitOfWork):
        self.memory_service = MemoryService(uow)

    async def store_reflection_memory(
        self,
        title: str,
        category: str,
        failure_summary: str,
        lessons_learned: str,
        incorrect_assumptions: list[str],
        improved_strategy: str,
        tools_used: list[str] | None = None,
        owner_id: int | None = None,
    ) -> MemoryRecordResponse:
        summary = (
            f"Failure: {failure_summary} | Lessons: {lessons_learned} | "
            f"Improved Strategy: {improved_strategy}"
        )
        return await self.memory_service.store_memory(
            MemoryStoreRequest(
                memory_type="reflection_memory",
                title=title,
                content_summary=summary,
                category=category,
                tools_used=tools_used or [],
                metadata={
                    "incorrect_assumptions": incorrect_assumptions,
                    "improved_strategy": improved_strategy,
                },
                importance_score=0.85,
                confidence_score=0.85,
                success_rate=0.5,
                source_type="REFLECTION_ENGINE",
            ),
            owner_id=owner_id,
        )


class MemoryCleanupService:
    """Expires TTL records and archives stale/low-quality memories."""

    def __init__(self, uow: AbstractUnitOfWork, vector_service: VectorService | None = None):
        self.uow = uow
        self.vectors = vector_service or VectorService()

    async def archive_expired(self) -> int:
        expired = await self.uow.memory_records.list_expired()
        for rec in expired:
            await self.uow.memory_records.update(rec, is_archived=True)
            await self.vectors.remove_memory(rec.collection_name, rec.memory_uid)
        await self.uow.commit()
        return len(expired)
