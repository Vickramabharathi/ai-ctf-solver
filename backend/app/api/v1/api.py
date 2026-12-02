"""
============================================
API v1 Router Aggregator
============================================
Mounts authentication, user management, challenges,
and diagnostics routes under the /api/v1 prefix.
============================================
"""

from fastapi import APIRouter

from app.api.v1.ai.routes import router as ai_router
from app.api.v1.analysis.routes import router as analysis_router
from app.api.v1.auth.routes import router as auth_router
from app.api.v1.challenges.routes import router as challenges_router
from app.api.v1.coach.routes import router as coach_router
from app.api.v1.health.routes import router as health_router
from app.api.v1.memory.routes import router as memory_router
from app.api.v1.rag.routes import router as rag_router
from app.api.v1.reasoning.routes import router as reasoning_router
from app.api.v1.solver.routes import router as solver_router
from app.api.v1.tools.routes import router as tools_router
from app.api.v1.users.routes import router as users_router

api_v1_router = APIRouter()

api_v1_router.include_router(
    auth_router,
    prefix="/auth",
    tags=["Authentication"],
)

api_v1_router.include_router(
    users_router,
    prefix="/users",
    tags=["Users & RBAC"],
)

api_v1_router.include_router(
    challenges_router,
    prefix="/challenges",
    tags=["Challenges & Workspaces"],
)

api_v1_router.include_router(
    analysis_router,
    prefix="/analysis",
    tags=["Static Analysis & Intelligence"],
)

api_v1_router.include_router(
    ai_router,
    prefix="/ai",
    tags=["Explainable AI Classification & Multi-Agent Engine"],
)

api_v1_router.include_router(
    tools_router,
    prefix="/tools",
    tags=["Autonomous Security Tool Execution Engine"],
)

api_v1_router.include_router(
    reasoning_router,
    prefix="/reasoning",
    tags=["Multi-Agent Cybersecurity Reasoning System"],
)

api_v1_router.include_router(
    memory_router,
    prefix="/memory",
    tags=["Self-Learning Memory & Knowledge Base"],
)

api_v1_router.include_router(
    rag_router,
    prefix="/rag",
    tags=["Retrieval-Augmented Generation (RAG)"],
)

api_v1_router.include_router(
    solver_router,
    prefix="/solver",
    tags=["Autonomous Solver & Write-ups"],
)

api_v1_router.include_router(
    coach_router,
    prefix="/coach",
    tags=["AI Coach, XAI & Learning Analytics"],
)

api_v1_router.include_router(
    health_router,
    prefix="/health",
    tags=["Health & Diagnostics"],
)
