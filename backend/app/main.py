"""
============================================
CTF Solver - FastAPI Application Entry Point
============================================
Main application module configuring:
- Application Lifespan (DB initialization and role seeding)
- OpenAPI documentation with security schemes
- Global Middlewares (CORS, RequestID, Logging, Rate Limiting)
- Global Exception Handlers
- API Version 1 routes (/api/v1)
============================================
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.analysis import plugins as _register_plugins  # noqa: F401
from app.api.v1.api import api_v1_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import get_logger, setup_logging
from app.core.middleware import LoggingMiddleware, RateLimitMiddleware, RequestIDMiddleware
from app.database.session import check_database_connectivity, init_db

# Initialize structured logging first
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Manages startup and shutdown lifecycle events.
    On startup: Initializes database tables and default roles.
    On shutdown: Closes remaining resources.
    """
    logger.info(
        "application_starting",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        database_url=settings.database_url_sync,
    )

    # Initialize database tables and seed roles (skipped during automated testing)
    if settings.APP_ENV != "testing":
        try:
            await init_db()
            logger.info("database_ready")
        except Exception as exc:
            logger.warning(
                "database_initialization_deferred",
                warning="Could not connect to database during startup. Tables will be created once DB is available.",
                error=str(exc),
            )

    yield  # Application processes requests here

    logger.info("application_shutdown_complete")


# Create FastAPI application instance
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Adaptive Explainable Multi-Agent AI CTF Solver platform.\n\n"
        "Features:\n"
        "- Clean Architecture & SOLID Design\n"
        "- PostgreSQL & SQLAlchemy 2.0 with Repository and Unit of Work patterns\n"
        "- JWT Access and Refresh Token Authentication\n"
        "- Role-Based Access Control (RBAC: Admin, Student, Instructor)\n"
        "- Explainable Reasoning and Automated Security Tooling"
    ),
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True},
)

# ---- Register Middlewares in proper order ----
# 1. Rate Limiting (outermost gatekeeper)
app.add_middleware(RateLimitMiddleware, requests_per_minute=settings.RATE_LIMIT_REQUESTS_PER_MINUTE)

# 2. Logging & Request Metrics
app.add_middleware(LoggingMiddleware)

# 3. Request Correlation ID
app.add_middleware(RequestIDMiddleware)

# 4. Cross-Origin Resource Sharing (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-RateLimit-Limit", "X-RateLimit-Remaining"],
)

# ---- Register Global Exception Handlers ----
register_exception_handlers(app)

# ---- Mount API v1 Routers ----
app.include_router(api_v1_router, prefix="/api/v1")


# ---- Root & System Endpoints ----
@app.get(
    "/health",
    tags=["System"],
    summary="Root Health Check",
    description="Quick health probe checking application and database status.",
)
async def root_health_check() -> dict:
    db_connected, latency, _ = await check_database_connectivity()
    return {
        "status": "healthy" if db_connected else "degraded",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "database_connected": db_connected,
        "database_latency_ms": latency,
    }


@app.get(
    "/",
    tags=["System"],
    summary="API Root Information",
    description="Returns metadata and navigation links for the CTF Solver API.",
)
async def root() -> dict:
    return {
        "message": f"Welcome to {settings.APP_NAME} API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/api/v1/health",
        "auth_endpoints": {
            "register": "/api/v1/auth/register",
            "login": "/api/v1/auth/login",
            "refresh": "/api/v1/auth/refresh",
            "logout": "/api/v1/auth/logout",
        },
    }
