"""
============================================
Self-Learning Memory API Routes (Phase 9)
============================================
Exposes REST endpoints under /api/v1/memory/...
- POST   /api/v1/memory/store
- GET    /api/v1/memory/search
- GET    /api/v1/memory/statistics
- GET    /api/v1/memory/{id}
- PUT    /api/v1/memory/{id}
- DELETE /api/v1/memory/{id}
- POST   /api/v1/memory/knowledge
- GET    /api/v1/memory/knowledge
- POST   /api/v1/memory/cleanup
============================================
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.database.models.user import User
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.dependencies.auth import get_current_active_user
from app.dependencies.database import get_uow
from app.schemas.memory import (
    KnowledgeCreateRequest,
    KnowledgeEntryResponse,
    MemoryRecordResponse,
    MemoryStatisticsResponse,
    MemoryStoreRequest,
    MemoryUpdateRequest,
    RAGQueryRequest,
    RAGQueryResponse,
)
from app.services.memory_services import (
    KnowledgeService,
    MemoryCleanupService,
    MemoryService,
    RetrievalService,
)

router = APIRouter()


@router.post(
    "/store",
    response_model=MemoryRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Store Searchable Versioned Memory",
)
async def store_memory(
    request: MemoryStoreRequest,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> MemoryRecordResponse:
    async with uow:
        service = MemoryService(uow)
        return await service.store_memory(
            request=request,
            owner_id=current_user.id if current_user else None,
        )


@router.get(
    "/search",
    response_model=RAGQueryResponse,
    summary="Semantic Search Over Cybersecurity Memories",
)
async def search_memory(
    q: str = Query(min_length=2, description="Semantic search query"),
    collection: str = Query(default="all", description="Target vector collection"),
    category: str = Query(default="", description="Challenge category boost"),
    difficulty: str = Query(default="", description="Difficulty boost"),
    top_k: int = Query(default=5, ge=1, le=25),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> RAGQueryResponse:
    async with uow:
        service = RetrievalService(uow)
        return await service.query_rag(
            RAGQueryRequest(
                query=q,
                collection_name=collection,
                category=category,
                difficulty=difficulty,
                top_k=top_k,
            )
        )


@router.get(
    "/statistics",
    response_model=MemoryStatisticsResponse,
    summary="Get Memory & RAG Performance Metrics",
)
async def get_memory_statistics(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> MemoryStatisticsResponse:
    async with uow:
        service = MemoryService(uow)
        return await service.get_statistics()


@router.post(
    "/knowledge",
    response_model=KnowledgeEntryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add Curated Cybersecurity Knowledge Entry",
)
async def create_knowledge_entry(
    request: KnowledgeCreateRequest,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> KnowledgeEntryResponse:
    async with uow:
        service = KnowledgeService(uow)
        return await service.add_knowledge(
            request=request,
            owner_id=current_user.id if current_user else None,
        )


@router.get(
    "/knowledge",
    response_model=list[KnowledgeEntryResponse],
    summary="List Curated Knowledge Base Entries",
)
async def list_knowledge_entries(
    domain: str | None = Query(default=None),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[KnowledgeEntryResponse]:
    async with uow:
        service = KnowledgeService(uow)
        return await service.list_knowledge(domain=domain)


@router.post(
    "/cleanup",
    summary="Archive Expired Memory Records",
)
async def cleanup_memories(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> dict[str, int]:
    async with uow:
        service = MemoryCleanupService(uow)
        archived_count = await service.archive_expired()
        return {"archived_count": archived_count}


@router.get(
    "/{id:int}",
    response_model=MemoryRecordResponse,
    summary="Get Memory Record by ID",
)
async def get_memory_by_id(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> MemoryRecordResponse:
    async with uow:
        service = MemoryService(uow)
        return await service.get_memory(id)


@router.put(
    "/{id:int}",
    response_model=MemoryRecordResponse,
    summary="Update and Version Memory Record",
)
async def update_memory_by_id(
    id: int,
    request: MemoryUpdateRequest,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> MemoryRecordResponse:
    async with uow:
        service = MemoryService(uow)
        return await service.update_memory(
            memory_id=id,
            request=request,
            actor_id=current_user.id if current_user else None,
        )


@router.delete(
    "/{id:int}",
    summary="Delete Memory Record",
)
async def delete_memory_by_id(
    id: int,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> dict[str, str]:
    async with uow:
        service = MemoryService(uow)
        return await service.delete_memory(
            memory_id=id,
            actor_id=current_user.id if current_user else None,
        )
