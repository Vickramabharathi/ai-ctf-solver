"""
============================================
Health Check API Routes (/api/v1/health)
============================================
Performs live connectivity checks against PostgreSQL database
and reports latency metrics and subsystem status.
============================================
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.database.session import check_database_connectivity, get_async_session
from app.schemas.health import ComponentStatus, HealthResponse

router = APIRouter()


@router.get(
    "",
    response_model=HealthResponse,
    summary="System Health & Database Connectivity Check",
    description="Executes a live query against the database, records round-trip latency, and reports system status.",
)
async def health_check(
    session: AsyncSession = Depends(get_async_session),
) -> HealthResponse:
    db_connected, db_latency, db_error = await check_database_connectivity(session)

    db_status = "healthy" if db_connected else "down"
    overall_status = "healthy" if db_connected else "degraded"

    components = {
        "database": ComponentStatus(
            name="PostgreSQL Database",
            status=db_status,
            latency_ms=db_latency,
            details="Connected" if db_connected else f"Connection error: {db_error}",
        ),
    }

    return HealthResponse(
        status=overall_status,
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        timestamp=datetime.now(UTC),
        components=components,
    )
