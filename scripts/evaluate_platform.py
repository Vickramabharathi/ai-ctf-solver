"""
============================================
Live Benchmark & Research Evaluation Runner (Phase 12)
============================================
Executes real in-process benchmarks against FastAPI ASGI + SQLite async DB
and outputs verified latency, concurrency, RAG, solver, and coach metrics JSON.
============================================
"""

from __future__ import annotations

import asyncio
import json
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from tests.conftest import (  # noqa: E402
    TestingSessionLocal,
    app,
    test_engine,
)
from app.core.security import create_access_token, hash_password  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.models.role import Role  # noqa: E402
from app.database.repositories.unit_of_work import SqlAlchemyUnitOfWork  # noqa: E402


async def _bootstrap_db_and_token() -> dict[str, str]:
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with TestingSessionLocal() as session:
        existing_roles = await session.execute(Role.__table__.select())
        if not existing_roles.first():
            for r_name in ("admin", "student", "instructor"):
                session.add(Role(name=r_name, description=f"{r_name} role"))
            await session.commit()

    uow = SqlAlchemyUnitOfWork(TestingSessionLocal)
    async with uow:
        user = await uow.users.get_by_username("eval_admin")
        if not user:
            user = await uow.users.create(
                email="eval@ctfsolver.local",
                username="eval_admin",
                hashed_password=hash_password("EvalPass123!"),
                full_name="Evaluator",
                is_active=True,
                is_verified=True,
            )
            role = await uow.roles.get_by_name("admin")
            if role:
                await uow.users.assign_role(user, role)
            await uow.commit()
            user = await uow.users.get_with_roles(user.id)
        tok = create_access_token(subject=user.id, roles=user.role_names)
        return {"Authorization": f"Bearer {tok}"}


async def _run_concurrency_tier(n_users: int) -> dict[str, float]:
    transport = httpx.ASGITransport(app=app)
    latencies: list[float] = []

    async def _one(ac: httpx.AsyncClient) -> int:
        t0 = time.perf_counter()
        res = await ac.get("/health")
        latencies.append((time.perf_counter() - t0) * 1000)
        return res.status_code

    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
        wall_t0 = time.perf_counter()
        statuses = await asyncio.gather(*[_one(ac) for _ in range(n_users)])
        wall_s = time.perf_counter() - wall_t0

    sorted_lat = sorted(latencies)
    p95_idx = min(len(sorted_lat) - 1, int(0.95 * len(sorted_lat)))
    ok_count = sum(1 for s in statuses if s == 200)
    return {
        "concurrent_requests": n_users,
        "success_count": ok_count,
        "error_rate": round((n_users - ok_count) / n_users, 4),
        "p50_ms": round(statistics.median(sorted_lat), 2),
        "p95_ms": round(sorted_lat[p95_idx], 2),
        "throughput_rps": round(n_users / max(wall_s, 0.0001), 2),
    }


def main() -> None:
    tracemalloc.start()
    headers = asyncio.run(_bootstrap_db_and_token())
    client = TestClient(app)

    # 1. End-to-End Sample Suite Evaluation (3 Challenges across domains)
    samples = [
        ("Eval Reverse ELF", "reverse", "eval_rev.bin", b"\x7fELF\x00HTB{eval_rev_01}\x00"),
        ("Eval Forensics PCAP", "forensics", "eval_cap.txt", b"stream data\nflag{eval_forensics_02}\n"),
        ("Eval Crypto RSA", "crypto", "eval_rsa.txt", b"n=91 e=3 flag{eval_crypto_03}\n"),
    ]
    solved_count = 0
    solve_times: list[int] = []
    retries_used: list[int] = []
    rag_latencies: list[float] = []
    coach_latencies: list[int] = []

    for title, cat, fname, payload in samples:
        c = client.post(
            "/api/v1/challenges",
            json={"title": title, "description": f"Benchmark {title}", "difficulty": "easy", "expected_category": cat, "points": 100},
            headers=headers,
        ).json()["data"]
        cid = c["id"]
        client.post(f"/api/v1/challenges/{cid}/upload", files=[("files", (fname, payload, "application/octet-stream"))], headers=headers)
        client.post(f"/api/v1/analysis/{cid}/start", headers=headers)

        t_rag = time.perf_counter()
        client.post("/api/v1/rag/query", json={"query": f"{cat} {title}", "top_k": 3}, headers=headers)
        rag_latencies.append((time.perf_counter() - t_rag) * 1000)

        s = client.post(f"/api/v1/solver/start/{cid}", json={"max_retries": 4}, headers=headers).json()
        if s.get("status") == "SOLVED" and s.get("verified_flag"):
            solved_count += 1
        solve_times.append(int(s.get("total_duration_ms", 0)))
        retries_used.append(int(s.get("retry_count", 0)))

        coach = client.post(
            "/api/v1/coach/chat",
            json={"question": "Why did the AI choose this tool?", "challenge_id": cid, "solved_challenge_id": s["id"]},
            headers=headers,
        ).json()
        coach_latencies.append(int(coach.get("response_time_ms", 0)))

    solver_metrics = client.get("/api/v1/solver/metrics", headers=headers).json()
    coach_metrics = client.get("/api/v1/coach/metrics", headers=headers).json()

    # 2. In-process Concurrency Load Tiers (50, 100, 250, 500)
    load_tiers = []
    for tier in (50, 100, 250, 500):
        load_tiers.append(asyncio.run(_run_concurrency_tier(tier)))

    _, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    report = {
        "evaluation_summary": {
            "sample_challenges_tested": len(samples),
            "sample_challenges_solved": solved_count,
            "flag_verification_accuracy": solver_metrics.get("verification_accuracy"),
            "explanation_completeness": solver_metrics.get("explanation_completeness"),
            "avg_solve_time_ms": round(statistics.mean(solve_times), 2),
            "avg_retries_per_challenge": round(statistics.mean(retries_used), 2),
            "avg_rag_query_latency_ms": round(statistics.mean(rag_latencies), 2),
            "avg_coaching_latency_ms": round(statistics.mean(coach_latencies), 2),
            "coach_explanation_quality": coach_metrics.get("explanation_quality_score"),
            "peak_python_traced_memory_mb": round(peak_mem / (1024 * 1024), 2),
        },
        "in_process_concurrency_benchmarks": load_tiers,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
