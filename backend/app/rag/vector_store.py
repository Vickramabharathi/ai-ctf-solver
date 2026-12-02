"""
============================================
Vector Database Abstraction & ChromaDB Integration (Phase 9)
============================================
Supports ChromaDB collections (`challenge_memory`, `strategy_memory`,
`reflection_memory`, `knowledge_memory`, `tool_memory`, `learning_memory`,
`evidence_memory`) behind a clean BaseVectorStore interface designed for
seamless future migration to Pinecone, Weaviate, Milvus, or Qdrant.
============================================
"""

import math
from abc import ABC, abstractmethod
from typing import Any

from app.core.config import settings

MEMORY_COLLECTIONS = [
    "challenge_memory",
    "evidence_memory",
    "strategy_memory",
    "reflection_memory",
    "knowledge_memory",
    "tool_memory",
    "learning_memory",
]


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Computes cosine similarity in [-1.0, 1.0], clamped safely to [0.0, 1.0]."""
    if len(vec_a) != len(vec_b) or not vec_a:
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=False))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    sim = dot / (norm_a * norm_b)
    return round(max(0.0, min(1.0, sim)), 6)


class BaseVectorStore(ABC):
    """Backend-agnostic vector store contract (Chroma, Pinecone, Weaviate, Milvus, Qdrant)."""

    backend_name: str

    @abstractmethod
    async def upsert(
        self,
        collection_name: str,
        doc_id: str,
        embedding: list[float],
        document: str,
        metadata: dict[str, Any],
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    async def query(
        self,
        collection_name: str,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, collection_name: str, doc_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    async def count(self, collection_name: str) -> int:
        raise NotImplementedError


class LocalCosineVectorStore(BaseVectorStore):
    """
    In-process dense vector store implementing exact ChromaDB collection semantics.
    Active during testing or when optional chromadb wheel is not installed.
    """

    backend_name = "local_cosine"

    def __init__(self) -> None:
        self._collections: dict[str, dict[str, dict[str, Any]]] = {
            name: {} for name in MEMORY_COLLECTIONS
        }

    def _get_coll(self, collection_name: str) -> dict[str, dict[str, Any]]:
        return self._collections.setdefault(collection_name, {})

    async def upsert(
        self,
        collection_name: str,
        doc_id: str,
        embedding: list[float],
        document: str,
        metadata: dict[str, Any],
    ) -> None:
        coll = self._get_coll(collection_name)
        coll[doc_id] = {
            "id": doc_id,
            "embedding": list(embedding),
            "document": document,
            "metadata": dict(metadata),
        }

    async def query(
        self,
        collection_name: str,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        target_names = (
            list(self._collections.keys()) if collection_name == "all" else [collection_name]
        )
        scored: list[dict[str, Any]] = []

        for cname in target_names:
            coll = self._get_coll(cname)
            for item in coll.values():
                meta = item["metadata"]
                if where:
                    if any(meta.get(k) != v for k, v in where.items()):
                        continue
                sim = cosine_similarity(query_embedding, item["embedding"])
                scored.append(
                    {
                        "id": item["id"],
                        "collection": cname,
                        "document": item["document"],
                        "metadata": meta,
                        "similarity": sim,
                    }
                )

        scored.sort(key=lambda x: x["similarity"], reverse=True)
        return scored[:top_k]

    async def delete(self, collection_name: str, doc_id: str) -> None:
        coll = self._get_coll(collection_name)
        coll.pop(doc_id, None)

    async def count(self, collection_name: str) -> int:
        if collection_name == "all":
            return sum(len(c) for c in self._collections.values())
        return len(self._get_coll(collection_name))


class ChromaVectorStore(BaseVectorStore):
    """ChromaDB persistent vector store adapter."""

    backend_name = "chromadb"

    def __init__(self, persist_directory: str | None = None, client: Any | None = None):
        self.persist_directory = persist_directory or settings.CHROMA_PERSIST_DIR
        if client is not None:
            self._client = client
        else:
            import chromadb  # type: ignore[import-not-found]

            self._client = chromadb.PersistentClient(path=self.persist_directory)

    def _get_collection(self, name: str) -> Any:
        return self._client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )

    async def upsert(
        self,
        collection_name: str,
        doc_id: str,
        embedding: list[float],
        document: str,
        metadata: dict[str, Any],
    ) -> None:
        coll = self._get_collection(collection_name)
        clean_meta = {
            k: (v if isinstance(v, str | int | float | bool) else str(v))
            for k, v in metadata.items()
        }
        coll.upsert(
            ids=[doc_id],
            embeddings=[embedding],
            documents=[document],
            metadatas=[clean_meta],
        )

    async def query(
        self,
        collection_name: str,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        target_names = MEMORY_COLLECTIONS if collection_name == "all" else [collection_name]
        results: list[dict[str, Any]] = []
        for cname in target_names:
            coll = self._get_collection(cname)
            n_items = coll.count()
            if n_items == 0:
                continue
            res = coll.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, n_items),
                where=where,
            )
            ids = res.get("ids", [[]])[0]
            docs = res.get("documents", [[]])[0]
            metas = res.get("metadatas", [[]])[0]
            dists = res.get("distances", [[]])[0]
            for doc_id, doc, meta, dist in zip(ids, docs, metas, dists, strict=False):
                sim = round(max(0.0, min(1.0, 1.0 - float(dist))), 6)
                results.append(
                    {
                        "id": doc_id,
                        "collection": cname,
                        "document": doc,
                        "metadata": meta or {},
                        "similarity": sim,
                    }
                )
        results.sort(key=lambda x: x["similarity"], reverse=True)
        return results[:top_k]

    async def delete(self, collection_name: str, doc_id: str) -> None:
        coll = self._get_collection(collection_name)
        coll.delete(ids=[doc_id])

    async def count(self, collection_name: str) -> int:
        if collection_name == "all":
            return sum(self._get_collection(c).count() for c in MEMORY_COLLECTIONS)
        return self._get_collection(collection_name).count()


# Process-wide singleton local store so API routes share vectors in tests/dev
_SHARED_LOCAL_STORE = LocalCosineVectorStore()


class VectorService:
    """
    Facade routing vector operations to ChromaDB (production) or LocalCosineVectorStore
    (testing / fallback) with future pluggability for Pinecone, Weaviate, Milvus, Qdrant.
    """

    SUPPORTED_BACKENDS = ("chromadb", "local", "pinecone", "weaviate", "milvus", "qdrant")

    def __init__(self, backend: str | None = None):
        self.backend_name = (backend or settings.VECTOR_DB_BACKEND).lower()
        self.store = self._init_store()

    def _init_store(self) -> BaseVectorStore:
        if settings.APP_ENV == "testing" or self.backend_name == "local":
            return _SHARED_LOCAL_STORE
        if self.backend_name == "chromadb":
            try:
                return ChromaVectorStore(settings.CHROMA_PERSIST_DIR)
            except ImportError:
                return _SHARED_LOCAL_STORE
        # Future migration adapters fall back safely until provider credentials/SDK are configured
        return _SHARED_LOCAL_STORE

    async def index_memory(
        self,
        collection_name: str,
        memory_uid: str,
        embedding: list[float],
        document: str,
        metadata: dict[str, Any],
    ) -> None:
        await self.store.upsert(collection_name, memory_uid, embedding, document, metadata)

    async def semantic_search(
        self,
        collection_name: str,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        return await self.store.query(collection_name, query_embedding, top_k=top_k, where=where)

    async def remove_memory(self, collection_name: str, memory_uid: str) -> None:
        await self.store.delete(collection_name, memory_uid)

    async def count_vectors(self, collection_name: str = "all") -> int:
        return await self.store.count(collection_name)
