"""
============================================
Structured Logging Module
============================================
Sets up structured JSON logging using structlog.

WHY STRUCTLOG?
- Produces machine-readable JSON logs (parseable by ELK, Datadog, etc.)
- Adds context automatically (timestamp, log level, module)
- Supports key-value pairs for rich debugging data
- Thread-safe and async-compatible

USAGE:
    from app.core.logging import get_logger
    logger = get_logger(__name__)

    logger.info("challenge_submitted", challenge_id=42, category="web")
    logger.error("tool_failed", tool="nmap", error="timeout")

OUTPUT (JSON):
    {
        "timestamp": "2024-01-15T10:30:00Z",
        "level": "info",
        "logger": "app.agents.coordinator",
        "event": "challenge_submitted",
        "challenge_id": 42,
        "category": "web"
    }
============================================
"""

import logging
import sys

import structlog

from app.core.config import settings


def setup_logging() -> None:
    """
    Configures structured logging for the entire application.

    This function should be called ONCE at application startup.
    It configures both structlog and the standard library logging
    to produce consistent, structured output.

    In development: colored, human-readable console output.
    In production: JSON-formatted output for log aggregation.
    """
    # Determine if we're in development mode
    is_dev = settings.APP_ENV == "development"

    # Map string log level to logging constant
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    # ---- Shared Processors ----
    # These processors run on EVERY log entry in order:
    shared_processors: list[structlog.types.Processor] = [
        # Adds the log level (info, error, etc.)
        structlog.stdlib.add_log_level,
        # Adds the logger name (module path)
        structlog.stdlib.add_logger_name,
        # Adds ISO-8601 timestamp
        structlog.processors.TimeStamper(fmt="iso"),
        # Formats stack traces nicely
        structlog.processors.StackInfoRenderer(),
        # Formats exception info
        structlog.processors.format_exc_info,
        # Decodes unicode properly
        structlog.processors.UnicodeDecoder(),
    ]

    # ---- Renderer ----
    # Development: pretty colored output for humans
    # Production: JSON for machines (ELK, CloudWatch, etc.)
    if is_dev:
        renderer = structlog.dev.ConsoleRenderer(
            colors=True,
            pad_event=35,  # Align log messages for readability
        )
    else:
        renderer = structlog.processors.JSONRenderer()

    # ---- Configure structlog ----
    structlog.configure(
        processors=[
            # Filter by log level early (performance)
            structlog.stdlib.filter_by_level,
            *shared_processors,
            # Prepare for the final renderer
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        # Use standard library logger as the backend
        logger_factory=structlog.stdlib.LoggerFactory(),
        # Cache logger instances for performance
        cache_logger_on_first_use=True,
    )

    # ---- Configure standard library logging ----
    # This ensures third-party libraries (uvicorn, sqlalchemy)
    # also produce structured output through structlog.
    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            # Extract the prepared event dict
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
    )

    # Set up the root logger handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.handlers.clear()  # Remove any existing handlers
    root_logger.addHandler(handler)
    root_logger.setLevel(log_level)

    # Quiet down noisy third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Creates a named, structured logger instance.

    Args:
        name: Logger name, typically __name__ of the calling module.
              This appears in log output as the 'logger' field.

    Returns:
        A structlog BoundLogger that supports .info(), .error(), etc.
        with arbitrary keyword arguments for structured context.

    Example:
        logger = get_logger(__name__)
        logger.info("agent_started", agent="coordinator", task_id="abc123")
    """
    return structlog.get_logger(name)
