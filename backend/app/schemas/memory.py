"""
============================================
Memory & RAG Pydantic v2 Schemas (Phase 9)
============================================
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

VALID_MEMORY_TYPES = {
    "challenge_memory",
    "evidence_memory",
    "strategy_memory",
    "tool_memory",
    "reflection_memory",
    "knowledge_memory",
    "learning_memory",
}


class MemoryStoreRequest(BaseModel):
    memory_type: str = Field(
        description=(
            "One of: challenge_memory, evidence_memory, strategy_memory, "
            "tool_memory, reflection_memory, knowledge_memory, learning_memory"
        )
    )
    title: str = Field(min_length=3, max_length=255)
    content_summary: str = Field(min_length=10, description="Concise verified summary (no CoT)")
    category: str = Field(default="Misc")
    difficulty: str = Field(default="medium")
    tags: list[str] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    importance_score: float = Field(default=0.7, ge=0.0, le=1.0)
    confidence_score: float = Field(default=0.8, ge=0.0, le=1.0)
    success_rate: float = Field(default=1.0, ge=0.0, le=1.0)
    source_type: str = Field(default="SYSTEM")
    source_id: int | None = None
    ttl_days: int | None = Field(default=None, ge=1, le=3650)


class MemoryUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    content_summary: str | None = Field(default=None, min_length=10)
    tags: list[str] | None = None
    tools_used: list[str] | None = None
    metadata: dict[str, Any] | None = None
    importance_score: float | None = Field(default=None, ge=0.0, le=1.0)
    confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)
    success_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    is_archived: bool | None = None
    change_reason: str = Field(default="Manual update")


class MemoryVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    version_number: int
    content_summary: str
    confidence_score: float
    change_reason: str
    created_at: datetime


class MemoryRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    memory_uid: str
    memory_type: str
    collection_name: str
    title: str
    content_summary: str
    category: str
    difficulty: str
    tags: list[str] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    version: int
    importance_score: float
    confidence_score: float
    success_rate: float
    quality_score: float
    retrieval_count: int
    source_type: str
    source_id: int | None = None
    is_archived: bool
    is_compressed: bool
    expires_at: datetime | None = None
    created_at: datetime
    deduplicated: bool = False
    contradiction_warning: str | None = None
    versions: list[MemoryVersionResponse] = Field(default_factory=list)


class RAGQueryRequest(BaseModel):
    query: str = Field(min_length=3)
    collection_name: str = Field(default="all")
    category: str = Field(default="")
    difficulty: str = Field(default="")
    tools: list[str] = Field(default_factory=list)
    top_k: int = Field(default=5, ge=1, le=25)
    max_context_tokens: int = Field(default=1200, ge=100, le=8000)
    challenge_id: int | None = None


class RankedMemoryHit(BaseModel):
    id: int
    memory_uid: str
    memory_type: str
    collection: str
    title: str
    content_summary: str
    category: str
    difficulty: str
    tools_used: list[str] = Field(default_factory=list)
    similarity: float
    rank_score: float
    ranking_breakdown: dict[str, Any] = Field(default_factory=dict)


class RAGQueryResponse(BaseModel):
    query: str
    collection_name: str
    results: list[RankedMemoryHit]
    context_text: str
    included_count: int
    context_token_count: int
    context_quality_score: float
    embedding_latency_ms: float
    retrieval_latency_ms: float
    avg_top_k_similarity: float


class KnowledgeCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    domain: str
    technique_type: str
    mitre_attack_id: str | None = None
    owasp_category: str | None = None
    summary: str = Field(min_length=10)
    command_references: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class KnowledgeEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    domain: str
    technique_type: str
    mitre_attack_id: str | None = None
    owasp_category: str | None = None
    summary: str
    command_references: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    memory_record_id: int | None = None


class MemoryStatisticsResponse(BaseModel):
    total_memories: int
    active_memories: int
    archived_memories: int
    total_vectors_indexed: int
    memories_by_type: dict[str, int]
    total_retrievals: int
    avg_retrieval_latency_ms: float
    avg_embedding_latency_ms: float
    avg_top_k_similarity: float
    memory_hit_rate: float
    embedding_provider: str
    embedding_model: str
    vector_backend: str
    knowledge_entries_count: int
