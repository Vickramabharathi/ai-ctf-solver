"""
============================================
Execution Metrics Service
============================================
Queries and aggregates container resource utilization and performance telemetry.
============================================
"""

from fastapi import HTTPException, status

from app.database.models.execution_metric import ExecutionMetric
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.sandbox.docker_driver import ContainerExecutionResult


class MetricsService:
    """Service managing sandbox performance metrics and resource accounting."""

    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow

    async def record_metrics(
        self, job_id: int, exec_result: ContainerExecutionResult
    ) -> ExecutionMetric:
        """Persists container CPU, memory, disk, and network metrics for a job."""
        return await self.uow.execution_metrics.create(
            job_id=job_id,
            cpu_percent=exec_result.cpu_percent,
            memory_mb=exec_result.memory_mb,
            memory_limit_mb=exec_result.memory_limit_mb,
            disk_read_mb=exec_result.disk_read_mb,
            disk_write_mb=exec_result.disk_write_mb,
            network_rx_kb=exec_result.network_rx_kb,
            network_tx_kb=exec_result.network_tx_kb,
            duration_ms=exec_result.duration_ms,
        )

    async def get_job_metrics(self, job_id: int) -> ExecutionMetric:
        """Retrieves recorded performance metrics for an execution job."""
        metric = await self.uow.execution_metrics.get_by_job_id(job_id)
        if not metric:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No metrics found for execution job {job_id}",
            )
        return metric
