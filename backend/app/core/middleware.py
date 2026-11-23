"""
============================================
Global Middleware Module
============================================
Provides:
1. RequestIDMiddleware: Generates or propagates X-Request-ID correlation headers.
2. LoggingMiddleware: Logs incoming requests and response status with latency.
3. RateLimitMiddleware: In-memory sliding window rate limiter per client IP.
============================================
"""

import time
import uuid
from collections import defaultdict
from collections.abc import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Assigns a unique correlation ID to every incoming request.
    Reads X-Request-ID from request headers if provided, otherwise generates a UUID4.
    Attaches the request ID to request.state and outgoing response headers.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Logs structured HTTP access logs:
    - HTTP method, URL path, query params, client IP, correlation ID
    - Response HTTP status code and latency in milliseconds
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.perf_counter()
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        client_host = request.client.host if request.client else "unknown"

        logger.info(
            "http_request_started",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            client_ip=client_host,
        )

        try:
            response = await call_next(request)
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

            logger.info(
                "http_request_finished",
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=duration_ms,
            )
            return response
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.exception(
                "http_request_failed",
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                duration_ms=duration_ms,
                error=str(exc),
            )
            raise


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Sliding window rate limiter per client IP.
    Protects against brute force and DDoS attacks.
    Limits requests to settings.RATE_LIMIT_REQUESTS_PER_MINUTE per IP per 60 seconds.
    Exempts OpenAPI docs and health endpoints.
    """

    def __init__(self, app, requests_per_minute: int | None = None):
        super().__init__(app)
        self.limit = requests_per_minute or settings.RATE_LIMIT_REQUESTS_PER_MINUTE
        # In-memory timestamp buckets: ip -> list of request timestamps
        self.request_history: dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Exempt documentation and static paths from rate limits
        exempt_prefixes = ("/docs", "/redoc", "/openapi.json", "/health", "/api/v1/health")
        if any(request.url.path.startswith(prefix) for prefix in exempt_prefixes):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        window = 60.0  # 1 minute sliding window

        # Clean old timestamps outside the window
        timestamps = [ts for ts in self.request_history[client_ip] if now - ts < window]
        self.request_history[client_ip] = timestamps

        if len(timestamps) >= self.limit:
            retry_after = int(window - (now - timestamps[0])) if timestamps else 60
            logger.warning(
                "rate_limit_exceeded",
                client_ip=client_ip,
                path=request.url.path,
                limit=self.limit,
            )
            return JSONResponse(
                status_code=429,
                content={
                    "error": "rate_limit_exceeded",
                    "message": "Too many requests. Please slow down.",
                    "details": {"retry_after_seconds": max(1, retry_after)},
                },
                headers={
                    "Retry-After": str(max(1, retry_after)),
                    "X-RateLimit-Limit": str(self.limit),
                    "X-RateLimit-Remaining": "0",
                },
            )

        # Record this request
        self.request_history[client_ip].append(now)
        remaining = self.limit - len(self.request_history[client_ip])

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.limit)
        response.headers["X-RateLimit-Remaining"] = str(max(0, remaining))
        return response
