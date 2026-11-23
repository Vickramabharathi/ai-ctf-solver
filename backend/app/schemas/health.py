"""
============================================
Health Check Schemas
============================================
Detailed component health models for live system checks.
============================================
"""

from datetime import datetime

from pydantic import BaseModel


class ComponentStatus(BaseModel):
    """Status details for a single subsystem component."""

    name: str
    status: str  # healthy | degraded | down
    latency_ms: float | None = None
    details: str | None = None


class HealthResponse(BaseModel):
    """Complete platform health response."""

    status: str  # healthy | degraded | down
    app_name: str
    version: str
    environment: str
    timestamp: datetime
    components: dict[str, ComponentStatus]
