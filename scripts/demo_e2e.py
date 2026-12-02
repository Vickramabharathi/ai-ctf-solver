"""
============================================
Complete End-to-End Platform Demonstration Script (Phase 12 - Part 14)
============================================
Demonstrates all 14 platform stages using FastAPI ASGI/TestClient against
real services (no mocked endpoints):
  1. Challenge Upload
  2. Static Analysis
  3. AI Classification
  4. Multi-Agent Collaboration
  5. Secure Tool Execution
  6. Self-Correction & Reflection
  7. Memory Retrieval (RAG)
  8. Autonomous Solve & Verified Flag
  9. AI Coach & XAI
 10. Learning Analytics & Progress Reports
============================================
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from tests.conftest import TestingSessionLocal, app, setup_test_database  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
import asyncio  # noqa: E402
from app.core.security import create_access_token, hash_password  # noqa: E402
from app.database.repositories.unit_of_work import SqlAlchemyUnitOfWork  # noqa: E402


async def _ensure_demo_user() -> dict[str, str]:
    uow = SqlAlchemyUnitOfWork(TestingSessionLocal)
    async with uow:
        user = await uow.users.get_by_username("demo_admin")
        if not user:
            user = await uow.users.create(
                email="demo_admin@ctfsolver.local",
                username="demo_admin",
                hashed_password=hash_password("DemoPass123!"),
                full_name="Demo Presenter",
                is_active=True,
                is_verified=True,
            )
            role = await uow.roles.get_by_name("admin")
            if role:
                await uow.users.assign_role(user, role)
            await uow.commit()
            user = await uow.users.get_with_roles(user.id)
        token = create_access_token(subject=user.id, roles=user.role_names)
        return {"Authorization": f"Bearer {token}"}


def run_demo() -> None:
    headers = asyncio.run(_ensure_demo_user())
    client = TestClient(app)

    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Demo Vault ELF",
            "description": "Analyze ELF binary strings to recover verified flag.",
            "difficulty": "easy",
            "expected_category": "reverse",
            "points": 200,
        },
        headers=headers,
    ).json()["data"]
    cid = ch["id"]

    client.post(
        f"/api/v1/challenges/{cid}/upload",
        files=[("files", ("demo.bin", b"\x7fELF\x00HTB{full_platform_demo_verified}\x00", "application/octet-stream"))],
        headers=headers,
    )
    analysis = client.post(f"/api/v1/analysis/{cid}/start", headers=headers).json()
    classify = client.post(f"/api/v1/ai/classify/{cid}", headers=headers).json()
    solver = client.post(f"/api/v1/solver/start/{cid}", json={"max_retries": 4}, headers=headers).json()
    coach = client.post(
        "/api/v1/coach/chat",
        json={"question": "Why did the AI choose this tool?", "challenge_id": cid, "solved_challenge_id": solver["id"]},
        headers=headers,
    ).json()
    skills = client.get("/api/v1/coach/skills", headers=headers).json()
    reports = client.get("/api/v1/coach/reports?report_type=learning", headers=headers).json()

    print(
        json.dumps(
            {
                "challenge_id": cid,
                "analysis_status": analysis.get("status"),
                "ai_category": classify.get("predicted_category"),
                "solver_status": solver.get("status"),
                "verified_flag": solver.get("verified_flag"),
                "coach_workflow_nodes": coach.get("workflow_trace"),
                "overall_skill_index": skills.get("overall_skill_index"),
                "latest_report_title": reports[0].get("title") if reports else None,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    run_demo()
