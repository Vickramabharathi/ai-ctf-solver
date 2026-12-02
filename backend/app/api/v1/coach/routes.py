"""
============================================
AI Coach & Personalized Learning API Routes (Phase 11)
============================================
Endpoints mounted at /api/v1/coach:
- POST /chat
- GET  /profile
- GET  /recommendations
- GET  /skills
- GET  /progress
- GET  /reports
- POST /explain
- GET  /metrics
============================================
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.database.models.user import User
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.dependencies.auth import get_current_active_user
from app.dependencies.database import get_uow
from app.schemas.coach import (
    CoachChatRequest,
    CoachChatResponse,
    CoachPerformanceMetricsResponse,
    ExplainRequest,
    LearningProfileResponse,
    ProgressDashboardResponse,
    ProgressReportResponse,
    RecommendationsBundleResponse,
    SkillsMatrixResponse,
    XAIExplanationResponse,
)
from app.services.coach_services import (
    CoachService,
    ExplanationService,
    LearningAnalyticsService,
    ProgressReportService,
    RecommendationService,
    SkillAssessmentService,
)

router = APIRouter()


@router.post(
    "/chat",
    response_model=CoachChatResponse,
    summary="Interactive AI Cybersecurity Coach (Beginner/Intermediate/Expert)",
)
async def coach_chat(
    request: CoachChatRequest,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> CoachChatResponse:
    async with uow:
        return await CoachService(uow).chat(current_user, request)


@router.get(
    "/profile",
    response_model=LearningProfileResponse,
    summary="Get Personalized Learning Profile & Analytics Snapshot",
)
async def get_learning_profile(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> LearningProfileResponse:
    async with uow:
        return await LearningAnalyticsService(uow).get_profile(current_user)


@router.get(
    "/recommendations",
    response_model=RecommendationsBundleResponse,
    summary="Get Adaptive Learning Path, Next Challenges & Certifications",
)
async def get_learning_recommendations(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> RecommendationsBundleResponse:
    async with uow:
        return await RecommendationService(uow).get_recommendations(current_user)


@router.get(
    "/skills",
    response_model=SkillsMatrixResponse,
    summary="Get 8-Category Cybersecurity Skill Assessment Matrix",
)
async def get_skill_assessments(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> SkillsMatrixResponse:
    async with uow:
        return await SkillAssessmentService(uow).evaluate_and_get_skills(current_user)


@router.get(
    "/progress",
    response_model=ProgressDashboardResponse,
    summary="Get Progress Dashboard Data (Timeline, Streaks, Weekly/Monthly Activity)",
)
async def get_learning_progress(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> ProgressDashboardResponse:
    async with uow:
        return await LearningAnalyticsService(uow).get_progress_dashboard(current_user)


@router.get(
    "/reports",
    response_model=list[ProgressReportResponse],
    summary="Generate & Retrieve Learning/Performance Reports (Markdown, HTML, PDF)",
)
async def get_or_generate_reports(
    report_type: str = Query(
        default="learning",
        description="learning | performance | skill_assessment | improvement_plan | weekly | monthly",
    ),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> list[ProgressReportResponse]:
    async with uow:
        return await ProgressReportService(uow).generate_and_list_reports(
            current_user, report_type=report_type
        )


@router.post(
    "/explain",
    response_model=XAIExplanationResponse,
    summary="Evidence-Based XAI Decision Explanation (Zero Chain-of-Thought)",
)
async def explain_ai_decision(
    request: ExplainRequest,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> XAIExplanationResponse:
    async with uow:
        return await ExplanationService(uow).explain_decision(current_user, request)


@router.get(
    "/metrics",
    response_model=CoachPerformanceMetricsResponse,
    summary="Get Phase 11 Coaching & Learning Effectiveness Metrics",
)
async def get_coach_metrics(
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)] = None,
) -> CoachPerformanceMetricsResponse:
    async with uow:
        return await CoachService(uow).get_performance_metrics(current_user)
