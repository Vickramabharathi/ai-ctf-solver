"""
============================================
Analysis Pipeline
============================================
Coordinates the step-by-step static analysis pipeline for a target file:
1. File Intelligence & Metadata Collection
2. Dynamic Plugin Matching via AnalyzerRegistry
3. Safe Static Tool Execution & Error Isolation
4. Result Normalization
============================================
"""

import time
from typing import Any

import structlog

from app.analysis.base import FileIntelligence, PluginOutput
from app.analysis.registry import analyzer_registry
from app.services.metadata_service import MetadataService

logger = structlog.get_logger(__name__)


class AnalysisPipeline:
    """Pipelines static inspection over individual files."""

    @classmethod
    async def analyze_file(
        cls,
        file_path: str,
        workspace_root: str | None = None,
        enabled_plugin_names: set[str] | None = None,
        context: dict[str, Any] | None = None,
    ) -> tuple[FileIntelligence, list[PluginOutput]]:
        """
        Executes static analysis workflow on a file.
        Returns extracted FileIntelligence and a list of normalized PluginOutput results.
        """
        logger.info("Executing static analysis pipeline on file", path=file_path)

        # 1. Collect comprehensive file intelligence
        file_info = MetadataService.collect_file_intelligence(
            file_path=file_path, workspace_root=workspace_root
        )

        # 2. Match applicable plugins
        applicable_plugins = analyzer_registry.get_applicable_plugins(file_info)
        if enabled_plugin_names is not None:
            applicable_plugins = [
                p for p in applicable_plugins if p.name in enabled_plugin_names
            ]

        results: list[PluginOutput] = []

        # 3. Execute each plugin safely
        for plugin in applicable_plugins:
            try:
                t0 = time.time()
                output = await plugin.analyze(
                    file_path=file_path,
                    file_info=file_info,
                    context=context,
                )
                output.execution_time = max(output.execution_time, time.time() - t0)
                results.append(output)
            except Exception as e:
                logger.error(
                    "Unexpected error executing plugin",
                    plugin=plugin.name,
                    file=file_info.filename,
                    error=str(e),
                )
                results.append(
                    PluginOutput(
                        plugin=plugin.name,
                        status="failed",
                        confidence=0.0,
                        execution_time=0.0,
                        error_message=f"Plugin execution failed: {str(e)}",
                    )
                )

        return file_info, results
