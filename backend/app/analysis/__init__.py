"""
============================================
Analysis Engine Package
============================================
Challenge Intelligence and Static Analysis Engine.
============================================
"""

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, IndicatorItem, PluginOutput
from app.analysis.orchestrator import AnalysisOrchestrator
from app.analysis.pipeline import AnalysisPipeline
from app.analysis.registry import AnalyzerRegistry, analyzer_registry

__all__ = [
    "BasePlugin",
    "FileIntelligence",
    "IndicatorItem",
    "EvidenceItem",
    "PluginOutput",
    "AnalyzerRegistry",
    "analyzer_registry",
    "AnalysisPipeline",
    "AnalysisOrchestrator",
]
