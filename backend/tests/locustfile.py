"""
============================================
Locust Load Testing Suite (Phase 12 - Part 7)
============================================
Supports staged concurrency testing:
  50 Users  -> locust -f backend/tests/locustfile.py -u 50   -r 10 --headless -t 30s
  100 Users -> locust -f backend/tests/locustfile.py -u 100  -r 20 --headless -t 30s
  250 Users -> locust -f backend/tests/locustfile.py -u 250  -r 25 --headless -t 60s
  500 Users -> locust -f backend/tests/locustfile.py -u 500  -r 50 --headless -t 60s
  1000 Users-> locust -f backend/tests/locustfile.py -u 1000 -r 50 --headless -t 60s
============================================
"""

from __future__ import annotations

import uuid

from locust import HttpUser, between, task


class CTFSolverUser(HttpUser):
    wait_time = between(0.5, 2.0)
    token: str | None = None

    def on_start(self) -> None:
        uid = uuid.uuid4().hex[:8]
        username = f"loaduser_{uid}"
        self.client.post(
            "/api/v1/auth/register",
            json={
                "email": f"{username}@example.com",
                "username": username,
                "password": "LoadTestPass123!",
                "full_name": "Load Tester",
            },
        )
        login_res = self.client.post(
            "/api/v1/auth/login",
            json={"email": f"{username}@example.com", "password": "LoadTestPass123!"},
        )
        if login_res.status_code == 200:
            self.token = login_res.json().get("access_token")

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    @task(4)
    def health_and_metrics(self) -> None:
        self.client.get("/health")
        self.client.get("/metrics")

    @task(3)
    def list_challenges_and_tools(self) -> None:
        self.client.get("/api/v1/challenges", headers=self._headers())
        self.client.get("/api/v1/tools/registry", headers=self._headers())

    @task(2)
    def rag_search_and_coach_skills(self) -> None:
        self.client.post(
            "/api/v1/rag/query",
            json={"query": "RSA small exponent e=3 reverse binary", "top_k": 3},
            headers=self._headers(),
        )
        self.client.get("/api/v1/coach/skills", headers=self._headers())

    @task(1)
    def coach_chat(self) -> None:
        self.client.post(
            "/api/v1/coach/chat",
            json={
                "question": "Why did the AI choose this tool?",
                "difficulty_mode": "beginner",
                "guidance_style": "hints_only",
            },
            headers=self._headers(),
        )
