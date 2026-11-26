"""
============================================
Analysis Pydantic v2 Schemas
============================================
Defines request and response schemas for static analysis jobs,
results, plugins, indicators, evidence, and AI-ready summaries.
============================================
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AnalysisJobStartRequest(BaseModel):
    """Optional configuration when triggering an analysis job."""

    enabled_plugins: list[str] | None = Field(
        default=None,
        description="Optional list of specific plugin names to execute. If omitted, all applicable plugins run.",
        examples=[["file", "strings", "entropy", "ioc", "elf", "pe"]],
    )
    force_reanalyze: bool = Field(
        default=False,
        description="If true, starts a fresh analysis job even if a completed job already exists.",
    )


class AnalysisJobResponse(BaseModel):
    """AnalysisJob response model."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    challenge_id: int
    status: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    total_files_analyzed: int = 0
    total_evidence_count: int = 0
    total_iocs_found: int = 0
    summary: dict[str, Any] = Field(default_factory=dict)
    error_message: str | None = None
    created_at: datetime


class AnalysisResultResponse(BaseModel):
    """AnalysisResult response model."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    file_id: int | None = None
    plugin_name: str
    status: str
    confidence: float
    execution_time: float
    findings: dict[str, Any] = Field(default_factory=dict)
    recommendations: list[str] = Field(default_factory=list)
    error_message: str | None = None
    created_at: datetime


class PluginResponse(BaseModel):
    """Cataloged plugin response model."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    version: str
    description: str
    category: str
    enabled: bool
    author: str


class IndicatorResponse(BaseModel):
    """Indicator of Compromise (IOC) or flag response model."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    file_id: int | None = None
    indicator_type: str
    value: str
    context: str | None = None
    confidence: float
    created_at: datetime


class EvidenceResponse(BaseModel):
    """Structured technical evidence response model."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    file_id: int | None = None
    category: str
    title: str
    description: str
    raw_data: dict[str, Any] = Field(default_factory=dict)
    severity: str
    weight: float
    confidence: float
    created_at: datetime


class AnalysisSummaryResponse(BaseModel):
    """Executive & technical analysis summary prepared for AI reasoning."""

    job_id: int
    challenge_id: int
    status: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    total_files_analyzed: int
    total_evidence_count: int
    total_iocs_found: int
    flags_found: list[str] = Field(default_factory=list)
    predicted_category: str
    category_scores: dict[str, float] = Field(default_factory=dict)
    key_findings: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
