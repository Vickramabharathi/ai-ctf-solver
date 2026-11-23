"""
============================================
Custom Exception Classes & Handlers
============================================
Defines application-specific exceptions and FastAPI exception handlers.

WHY CUSTOM EXCEPTIONS?
- Consistent error response format across the entire API
- Proper HTTP status codes for different error types
- Structured error logging with context
- Clean separation between business logic errors and HTTP errors

DESIGN:
    All custom exceptions inherit from CTFSolverError.
    Each exception maps to a specific HTTP status code.
    The global exception handler converts them to JSON responses.

USAGE:
    from app.core.exceptions import NotFoundError, ValidationError

    raise NotFoundError("Challenge", challenge_id=42)
    # Returns: {"error": "not_found", "message": "Challenge not found", "details": {"challenge_id": 42}}
============================================
"""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.logging import get_logger

logger = get_logger(__name__)


# ============================================
# Base Exception
# ============================================


class CTFSolverError(Exception):
    """
    Base exception for all CTF Solver application errors.

    All custom exceptions inherit from this class to provide:
    - A consistent error code (snake_case identifier)
    - A human-readable message
    - An HTTP status code
    - Optional detail context (key-value pairs)
    """

    def __init__(
        self,
        message: str = "An unexpected error occurred",
        error_code: str = "internal_error",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


# ============================================
# Client Errors (4xx)
# ============================================


class BadRequestError(CTFSolverError):
    """Raised when the client sends an invalid request (400)."""

    def __init__(
        self,
        message: str = "Bad request",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message=message,
            error_code="bad_request",
            status_code=400,
            details=details,
        )


class AuthenticationError(CTFSolverError):
    """Raised when authentication fails (401)."""

    def __init__(
        self,
        message: str = "Authentication required",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message=message,
            error_code="authentication_error",
            status_code=401,
            details=details,
        )


class AuthorizationError(CTFSolverError):
    """Raised when the user lacks permission (403)."""

    def __init__(
        self,
        message: str = "Permission denied",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message=message,
            error_code="authorization_error",
            status_code=403,
            details=details,
        )


class NotFoundError(CTFSolverError):
    """
    Raised when a requested resource doesn't exist (404).

    Usage:
        raise NotFoundError("Challenge", challenge_id=42)
        # message: "Challenge not found"
        # details: {"challenge_id": 42}
    """

    def __init__(self, resource: str = "Resource", **kwargs: Any):
        super().__init__(
            message=f"{resource} not found",
            error_code="not_found",
            status_code=404,
            details=kwargs,
        )


class ConflictError(CTFSolverError):
    """Raised when there's a resource conflict, e.g., duplicate entry (409)."""

    def __init__(
        self,
        message: str = "Resource conflict",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message=message,
            error_code="conflict",
            status_code=409,
            details=details,
        )


class RateLimitError(CTFSolverError):
    """Raised when the client exceeds rate limits (429)."""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message=message,
            error_code="rate_limit_exceeded",
            status_code=429,
            details=details,
        )


class ValidationError(CTFSolverError):
    """Raised when input validation fails (422)."""

    def __init__(
        self,
        message: str = "Validation failed",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message=message,
            error_code="validation_error",
            status_code=422,
            details=details,
        )


# ============================================
# Server Errors (5xx)
# ============================================


class ServiceUnavailableError(CTFSolverError):
    """Raised when an external service is unavailable (503)."""

    def __init__(
        self,
        service: str = "Service",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message=f"{service} is currently unavailable",
            error_code="service_unavailable",
            status_code=503,
            details=details,
        )


class LLMError(CTFSolverError):
    """Raised when an LLM provider fails (502)."""

    def __init__(
        self,
        provider: str = "LLM",
        message: str = "LLM request failed",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message=f"{provider}: {message}",
            error_code="llm_error",
            status_code=502,
            details=details,
        )


class ToolExecutionError(CTFSolverError):
    """Raised when a security tool fails to execute (500)."""

    def __init__(
        self,
        tool: str = "tool",
        message: str = "Execution failed",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message=f"Tool '{tool}': {message}",
            error_code="tool_execution_error",
            status_code=500,
            details=details,
        )


class SandboxError(CTFSolverError):
    """Raised when the Docker sandbox encounters an error (500)."""

    def __init__(
        self,
        message: str = "Sandbox execution failed",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message=message,
            error_code="sandbox_error",
            status_code=500,
            details=details,
        )


# ============================================
# Exception Handlers (registered with FastAPI)
# ============================================


def register_exception_handlers(app: FastAPI) -> None:
    """
    Registers global exception handlers with the FastAPI application.

    This ensures ALL exceptions return consistent JSON responses
    and are properly logged with context.

    Called once during app startup in main.py.
    """

    @app.exception_handler(CTFSolverError)
    async def ctf_solver_exception_handler(
        request: Request, exc: CTFSolverError
    ) -> JSONResponse:
        """
        Handles all CTFSolverError subclasses.
        Logs the error with context and returns a structured JSON response.
        """
        logger.error(
            "application_error",
            error_code=exc.error_code,
            message=exc.message,
            status_code=exc.status_code,
            details=exc.details,
            path=str(request.url),
            method=request.method,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.error_code,
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """
        Catches any unhandled exceptions (safety net).
        Prevents stack traces from leaking to the client.
        Always returns a generic 500 error to the user.
        """
        logger.exception(
            "unhandled_exception",
            error_type=type(exc).__name__,
            error_message=str(exc),
            path=str(request.url),
            method=request.method,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_error",
                "message": "An unexpected error occurred",
                "details": {},
            },
        )
