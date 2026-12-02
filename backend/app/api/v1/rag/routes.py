"""
============================================
RAG API Routes (Phase 9)
============================================
Exposes REST endpoints under /api/v1/rag/...
- POST /api/v1/rag/query
- GET  /api/v1/rag/context
============================================
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.database.models.user import User
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.dependencies.auth import get_current_active_user
from app.dependencies.database import get_uow
from app.schemas.memory import RAGQueryRequest, RAGQueryResponse
from app.services.memory_services import RetrievalService

router = APIRouter()


@router.post(
    "/query",
    response_model=RAGQueryResponse,
    summary="Execute Full RAG Retrieval & Context Assembly",
)
async def query_rag(
    request: RAGQueryRequest,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> RAGQueryResponse:
    async with uow:
        service = RetrievalService(uow)
        return await service.query_rag(request)


@router.get(
    "/context",
    response_model=RAGQueryResponse,
    summary="Build LLM-Ready Context Window for Challenge/Query",
)
async def get_rag_context(
    q: str = Query(min_length=2, description="Target challenge query or description"),
    category: str = Query(default="", description="Target CTF category"),
    difficulty: str = Query(default="", description="Target difficulty"),
    top_k: int = Query(default=5, ge=1, le=20),
    max_tokens: int = Query(default=1200, ge=100, le=8000),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> RAGQueryResponse:
    async with uow:
        service = RetrievalService(uow)
        return await service.query_rag(
            RAGQueryRequest(
                query=q,
                category=category,
                difficulty=difficulty,
                top_k=top_k,
                max_context_tokens=max_tokens,
            )
        )
