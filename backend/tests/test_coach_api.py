"""
============================================
AI Coach, 6-Node LangGraph Workflow & Learning Analytics API Tests (Phase 11)
============================================
"""

import base64

from fastapi.testclient import TestClient


def test_coach_endpoints_require_authentication(client: TestClient):
    res = client.get("/api/v1/coach/profile")
    assert res.status_code == 401


def test_coach_full_learning_cycle_and_analytics_api(
    client: TestClient,
    admin_token_headers: dict[str, str],
):
    # 1. Create and autonomously solve a challenge so Phase 11 reads real Phase 10 telemetry
    ch_res = client.post(
        "/api/v1/challenges",
        json={
            "title": "Coach Binary Lesson",
            "description": "Learn strings and binary inspection.",
            "difficulty": "easy",
            "expected_category": "reverse",
            "points": 100,
        },
        headers=admin_token_headers,
    )
    assert ch_res.status_code == 201
    cid = ch_res.json()["data"]["id"]

    up_res = client.post(
        f"/api/v1/challenges/{cid}/upload",
        files=[("files", ("lesson.bin", b"\x7fELF\x00flag{coach_lesson_verified}\x00", "application/octet-stream"))],
        headers=admin_token_headers,
    )
    assert up_res.status_code == 200

    solve_res = client.post(
        f"/api/v1/solver/start/{cid}",
        json={"max_retries": 4},
        headers=admin_token_headers,
    )
    assert solve_res.status_code == 200
    solved_id = solve_res.json()["id"]

    # 2. Interactive Coach Chat (Beginner Mode + Hints Only + 6-node LangGraph verification)
    chat_res = client.post(
        "/api/v1/coach/chat",
        json={
            "question": "Why did the AI choose this tool?",
            "challenge_id": cid,
            "solved_challenge_id": solved_id,
            "difficulty_mode": "beginner",
            "guidance_style": "hints_only",
        },
        headers=admin_token_headers,
    )
    assert chat_res.status_code == 200
    chat = chat_res.json()
    assert chat["difficulty_mode"] == "beginner"
    assert chat["workflow_trace"] == [
        "Learning Analysis",
        "Skill Assessment",
        "Recommendation Generator",
        "Explanation Generator",
        "Coach Response",
        "Progress Update",
    ]
    assert chat["explanation"]["confidence_score"] > 0
    assert chat["explanation"]["decision_summary"]
    assert chat["explanation"]["risk_assessment"]

    # 3. Standalone XAI Explain endpoint (Expert mode)
    exp_res = client.post(
        "/api/v1/coach/explain",
        json={
            "challenge_id": cid,
            "solved_challenge_id": solved_id,
            "question": "Provide an expert explanation and another solution.",
            "difficulty_mode": "expert",
            "guidance_style": "alternative",
        },
        headers=admin_token_headers,
    )
    assert exp_res.status_code == 200
    exp = exp_res.json()
    assert len(exp["alternative_approaches"]) >= 1
    assert len(exp["evidence_used"]) >= 1

    # 4. Learning Profile
    prof_res = client.get("/api/v1/coach/profile", headers=admin_token_headers)
    assert prof_res.status_code == 200
    prof = prof_res.json()
    assert prof["challenges_solved"] >= 1
    assert prof["total_coaching_sessions"] >= 1
    assert prof["learning_streak_days"] >= 1

    # 5. 8-Category Skills Matrix
    skills_res = client.get("/api/v1/coach/skills", headers=admin_token_headers)
    assert skills_res.status_code == 200
    skills_body = skills_res.json()
    assert len(skills_body["skills"]) == 8
    cats = {s["category"] for s in skills_body["skills"]}
    assert "Reverse Engineering" in cats
    assert "Crypto" in cats
    assert "Web Security" in cats
    assert "Forensics" in cats
    assert "Binary Exploitation" in cats
    assert "Steganography" in cats
    assert "OSINT" in cats
    assert "Miscellaneous" in cats

    # 6. Adaptive Recommendations
    rec_res = client.get("/api/v1/coach/recommendations", headers=admin_token_headers)
    assert rec_res.status_code == 200
    rec_body = rec_res.json()
    assert len(rec_body["recommendations"]) >= 1
    assert rec_body["total_estimated_minutes"] > 0

    # 7. Progress Dashboard & Timeline
    prog_res = client.get("/api/v1/coach/progress", headers=admin_token_headers)
    assert prog_res.status_code == 200
    prog = prog_res.json()
    assert len(prog["recent_timeline"]) >= 1
    assert len(prog["weekly_activity"]) >= 1

    # 8. Reports (Weekly summary with Markdown, HTML & PDF exports)
    rep_res = client.get("/api/v1/coach/reports?report_type=weekly", headers=admin_token_headers)
    assert rep_res.status_code == 200
    reports = rep_res.json()
    assert len(reports) >= 1
    assert reports[0]["report_type"] == "weekly"
    assert base64.b64decode(reports[0]["pdf_base64"]).startswith(b"%PDF-1.4")

    # 9. Coaching Performance Metrics
    met_res = client.get("/api/v1/coach/metrics", headers=admin_token_headers)
    assert met_res.status_code == 200
    met = met_res.json()
    assert met["user_engagement_sessions"] >= 1
    assert met["explanation_quality_score"] == 1.0
