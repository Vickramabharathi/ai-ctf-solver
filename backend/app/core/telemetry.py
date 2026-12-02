"""
============================================
Prometheus Telemetry & Observability Registry (Phase 12)
============================================
Zero-dependency, thread-safe in-memory metrics collector that tracks:
- HTTP request counts, status codes, and latency histograms/averages
- Rate-limit hits
- Database, Vector DB, Tool Execution, Solver, Coach, and LLM gauges
Exposes standard Prometheus text exposition format (text/plain; version=0.0.4).
============================================
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict
from typing import Any

PROCESS_START_TIME = time.time()


class TelemetryRegistry:
    """Thread-safe metrics registry exporting Prometheus text format."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.http_requests_total: dict[tuple[str, str, int], int] = defaultdict(int)
        self.http_duration_sum_ms: float = 0.0
        self.http_duration_count: int = 0
        self.rate_limit_blocks_total: int = 0

    def record_http_request(self, method: str, path: str, status_code: int, duration_ms: float) -> None:
        # Normalize numeric path segments so metric cardinality stays bounded
        parts = [("<id>" if seg.isdigit() else seg) for seg in path.split("/")]
        norm_path = "/".join(parts) or "/"
        with self._lock:
            self.http_requests_total[(method.upper(), norm_path, int(status_code))] += 1
            self.http_duration_sum_ms += float(duration_ms)
            self.http_duration_count += 1

    def record_rate_limit_block(self) -> None:
        with self._lock:
            self.rate_limit_blocks_total += 1

    def render_prometheus(self, live_gauges: dict[str, Any] | None = None) -> str:
        """Render all application and platform gauges in Prometheus 0.0.4 format."""
        gauges = live_gauges or {}
        lines: list[str] = [
            "# HELP ctf_http_requests_total Total HTTP requests handled by FastAPI",
            "# TYPE ctf_http_requests_total counter",
        ]
        with self._lock:
            for (method, path, status), count in sorted(self.http_requests_total.items()):
                lines.append(
                    f'ctf_http_requests_total{{method="{method}",path="{path}",status="{status}"}} {count}'
                )
            avg_ms = (
                round(self.http_duration_sum_ms / self.http_duration_count, 3)
                if self.http_duration_count
                else 0.0
            )
            req_count = self.http_duration_count
            sum_ms = round(self.http_duration_sum_ms, 3)
            rl_blocks = self.rate_limit_blocks_total

        lines.extend(
            [
                "# HELP ctf_http_request_duration_ms_sum Cumulative HTTP request latency in ms",
                "# TYPE ctf_http_request_duration_ms_sum counter",
                f"ctf_http_request_duration_ms_sum {sum_ms}",
                "# HELP ctf_http_request_duration_ms_count Total timed HTTP requests",
                "# TYPE ctf_http_request_duration_ms_count counter",
                f"ctf_http_request_duration_ms_count {req_count}",
                "# HELP ctf_http_request_duration_ms_avg Average HTTP latency in ms",
                "# TYPE ctf_http_request_duration_ms_avg gauge",
                f"ctf_http_request_duration_ms_avg {avg_ms}",
                "# HELP ctf_rate_limit_blocks_total Total requests rejected by rate limiter",
                "# TYPE ctf_rate_limit_blocks_total counter",
                f"ctf_rate_limit_blocks_total {rl_blocks}",
                "# HELP ctf_process_uptime_seconds Application uptime in seconds",
                "# TYPE ctf_process_uptime_seconds gauge",
                f"ctf_process_uptime_seconds {round(time.time() - PROCESS_START_TIME, 2)}",
                "# HELP ctf_process_cpu_seconds_total Process user+system CPU time in seconds",
                "# TYPE ctf_process_cpu_seconds_total counter",
                f"ctf_process_cpu_seconds_total {round(time.process_time(), 4)}",
            ]
        )

        metric_meta = {
            "ctf_db_connected": ("Database connectivity status (1=up, 0=down)", "gauge"),
            "ctf_db_latency_ms": ("Database health probe latency in ms", "gauge"),
            "ctf_challenges_total": ("Total registered CTF challenges", "gauge"),
            "ctf_tool_executions_total": ("Total sandboxed tool execution jobs", "gauge"),
            "ctf_agent_sessions_total": ("Total multi-agent reasoning sessions", "gauge"),
            "ctf_memory_records_total": ("Total stored RAG memory records", "gauge"),
            "ctf_rag_retrievals_total": ("Total RAG retrieval queries executed", "gauge"),
            "ctf_solved_challenges_total": ("Total autonomous solver sessions", "gauge"),
            "ctf_solved_challenges_verified_total": ("Total verified solved sessions", "gauge"),
            "ctf_coaching_sessions_total": ("Total AI coach tutoring interactions", "gauge"),
            "ctf_llm_requests_total": ("Total LLM provider usage logs", "gauge"),
            "ctf_llm_tokens_total": ("Total cumulative LLM tokens logged", "gauge"),
        }
        for key, (help_txt, mtype) in metric_meta.items():
            if key in gauges:
                lines.append(f"# HELP {key} {help_txt}")
                lines.append(f"# TYPE {key} {mtype}")
                lines.append(f"{key} {gauges[key]}")

        return "\n".join(lines) + "\n"


telemetry_registry = TelemetryRegistry()
