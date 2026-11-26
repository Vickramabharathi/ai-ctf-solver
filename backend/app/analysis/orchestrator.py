"""
============================================
Analysis Orchestrator
============================================
Coordinates static analysis jobs across challenge workspaces.
Discovers challenge files, dispatches pipeline runs, aggregates evidence,
extracts IOCs, computes candidate category scores, and commits results to PostgreSQL.
============================================
"""

import os
from datetime import UTC, datetime
from pathlib import Path

import structlog

from app.analysis.pipeline import AnalysisPipeline
from app.database.models.analysis_job import AnalysisJob
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.services.evidence_service import EvidenceService

logger = structlog.get_logger(__name__)


class AnalysisOrchestrator:
    """Orchestrates challenge static analysis runs."""

    @classmethod
    async def run_analysis(
        cls,
        uow: AbstractUnitOfWork,
        job_id: int,
        challenge_id: int,
        enabled_plugins: list[str] | None = None,
    ) -> AnalysisJob:
        """
        Executes complete static analysis job on a challenge workspace.
        """
        job = await uow.analysis_jobs.get_by_id(job_id)
        if not job:
            raise ValueError(f"AnalysisJob {job_id} not found")

        workspace = await uow.workspaces.get_by_challenge_id(challenge_id)
        if not workspace:
            raise ValueError(f"Workspace for challenge {challenge_id} not found")

        workspace_dir = Path(workspace.workspace_dir).resolve()
        uploads_dir = workspace_dir / "uploads"
        analysis_dir = workspace_dir / "analysis"

        # Update job to RUNNING
        await uow.analysis_jobs.update(
            job,
            status="RUNNING",
            started_at=datetime.now(UTC),
        )
        await uow.commit()

        try:
            # 1. Discover all files to analyze in uploads/ and analysis/
            target_files: list[Path] = []
            for scan_dir in (uploads_dir, analysis_dir):
                if scan_dir.exists():
                    for root, _, files in os.walk(scan_dir):
                        for f in files:
                            target_files.append(Path(root) / f)

            total_files = len(target_files)
            all_evidence_count = 0
            all_iocs_count = 0
            flags_discovered: list[str] = []
            category_votes: dict[str, float] = {
                "reverse": 0.0,
                "pwn": 0.0,
                "forensics": 0.0,
                "crypto": 0.0,
                "web": 0.0,
                "stego": 0.0,
                "misc": 1.0,
            }

            # Map known challenge_files by relative or filename
            db_files = await uow.challenge_files.get_by_challenge_id(challenge_id)
            file_map = {f.filename: f.id for f in db_files}

            enabled_set = set(enabled_plugins) if enabled_plugins else None

            # 2. Run pipeline for each file
            for file_path in target_files:
                matched_file_id = file_map.get(file_path.name)

                file_info, plugin_outputs = await AnalysisPipeline.analyze_file(
                    file_path=str(file_path),
                    workspace_root=str(workspace_dir),
                    enabled_plugin_names=enabled_set,
                )

                for output in plugin_outputs:
                    # Persist AnalysisResult
                    await uow.analysis_results.create(
                        job_id=job_id,
                        file_id=matched_file_id,
                        plugin_name=output.plugin,
                        status=output.status,
                        confidence=output.confidence,
                        execution_time=output.execution_time,
                        findings=output.findings,
                        recommendations=output.recommendations,
                        error_message=output.error_message,
                    )

                    # Persist Evidence
                    if output.evidence_items:
                        recorded = await EvidenceService.record_evidence(
                            uow=uow,
                            job_id=job_id,
                            evidence_items=output.evidence_items,
                            file_id=matched_file_id,
                        )
                        all_evidence_count += len(recorded)

                        # Vote on candidate categories based on evidence
                        for ev in output.evidence_items:
                            if ev.category == "BINARY":
                                category_votes["reverse"] += 3.0
                                category_votes["pwn"] += 2.0
                            elif ev.category == "FORENSIC":
                                category_votes["forensics"] += 3.0
                            elif ev.category == "CRYPTO":
                                category_votes["crypto"] += 3.0
                            elif ev.category == "STEGO":
                                category_votes["stego"] += 3.0
                            elif ev.category == "WEB":
                                category_votes["web"] += 3.0

                    # Persist Indicators (IOCs)
                    if output.indicators:
                        for ind in output.indicators:
                            await uow.indicators.create(
                                job_id=job_id,
                                file_id=matched_file_id,
                                indicator_type=ind.indicator_type,
                                value=ind.value,
                                context=ind.context,
                                confidence=ind.confidence,
                            )
                            all_iocs_count += 1
                            if ind.indicator_type == "FLAG" and ind.value not in flags_discovered:
                                flags_discovered.append(ind.value)

                    # Persist ToolExecutions
                    if output.tool_executions:
                        for tex in output.tool_executions:
                            await uow.tool_executions.create(
                                job_id=job_id,
                                tool_name=tex.tool_name,
                                command=tex.command,
                                exit_code=tex.exit_code,
                                stdout=tex.stdout,
                                stderr=tex.stderr,
                                execution_time=tex.execution_time,
                            )

            # Compute category candidates
            sorted_categories = sorted(category_votes.items(), key=lambda x: x[1], reverse=True)
            top_category = sorted_categories[0][0] if sorted_categories else "misc"

            summary = {
                "status": "COMPLETED",
                "total_files_analyzed": total_files,
                "total_evidence_count": all_evidence_count,
                "total_iocs_found": all_iocs_count,
                "flags_found": flags_discovered,
                "predicted_category": top_category,
                "category_scores": dict(sorted_categories),
            }

            # Mark job completed
            completed_job = await uow.analysis_jobs.update(
                job,
                status="COMPLETED",
                completed_at=datetime.now(UTC),
                total_files_analyzed=total_files,
                total_evidence_count=all_evidence_count,
                total_iocs_found=all_iocs_count,
                summary=summary,
            )
            await uow.commit()
            return completed_job

        except Exception as e:
            logger.error("Analysis job execution failed", job_id=job_id, error=str(e))
            failed_job = await uow.analysis_jobs.update(
                job,
                status="FAILED",
                completed_at=datetime.now(UTC),
                error_message=str(e),
            )
            await uow.commit()
            return failed_job
