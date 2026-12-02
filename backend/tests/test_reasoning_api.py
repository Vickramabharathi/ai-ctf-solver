"""
============================================
Multi-Agent Reasoning REST API Integration Tests (Phase 7)
============================================
Tests endpoints under /api/v1/reasoning/...
============================================
"""

from fastapi.testclient import TestClient


def test_list_expert_agents(client: TestClient, admin_token_headers: dict[str, str]):
    res = client.get("/api/v1/reasoning/agents", headers=admin_token_headers)
    assert res.status_code == 200
    catalog = res.json()
    assert len(catalog) == 8
    names = {item["name"] for item in catalog}
    assert "CryptoAgent" in names
    assert "WebSecurityAgent" in names
    assert "ReverseEngineeringAgent" in names
    assert "ForensicsAgent" in names
    assert "BinaryExploitationAgent" in names
    assert "SteganographyAgent" in names
    assert "OSINTAgent" in names
    assert "MiscAgent" in names


def test_collaborative_reasoning_lifecycle_and_memory(
    client: TestClient, admin_token_headers: dict[str, str]
):
    # 1. Create a Web Security Challenge
    ch_res = client.post(
        "/api/v1/challenges",
        json={
            "title": "Blind SQLi Login Portal",
            "description": "Investigate PHP login endpoint for SQL injection and LFI flaws using sqlmap.",
            "difficulty": "hard",
            "expected_category": "web",
            "points": 300,
        },
        headers=admin_token_headers,
    )
    assert ch_res.status_code == 201
    challenge_id = ch_res.json()["data"]["id"]

    # 2. Upload web app source file
    upload_res = client.post(
        f"/api/v1/challenges/{challenge_id}/upload",
        files=[("files", ("login_app.py", b"sql = 'SELECT * FROM users WHERE id=' + user_id", "text/plain"))],
        headers=admin_token_headers,
    )
    assert upload_res.status_code == 200

    # 3. Trigger multi-agent collaborative reasoning
    run_res = client.post(
        f"/api/v1/reasoning/{challenge_id}/run",
        json={"provider": "mock"},
        headers=admin_token_headers,
    )
    assert run_res.status_code == 200
    data = run_res.json()

    assert data["session"]["status"] == "COMPLETED"
    assert data["session"]["primary_domain"] == "Web Security"
    assert len(data["agent_reasonings"]) == 8
    assert len(data["confidence_assessments"]) == 8
    assert data["judge_decision"]["selected_agent"] == "WebSecurityAgent"
    assert data["plan"]["estimated_complexity"] == "HIGH"
    assert len(data["plan"]["steps"]) >= 3

    session_id = data["session"]["id"]

    # 4. Query session detail by ID
    detail_res = client.get(
        f"/api/v1/reasoning/sessions/{session_id}",
        headers=admin_token_headers,
    )
    assert detail_res.status_code == 200
    assert detail_res.json()["session"]["id"] == session_id

    # 5. Query latest reasoning for challenge
    latest_res = client.get(
        f"/api/v1/reasoning/{challenge_id}/latest",
        headers=admin_token_headers,
    )
    assert latest_res.status_code == 200
    assert latest_res.json()["judge_decision"]["selected_agent"] == "WebSecurityAgent"

    # 6. Query experiential memory persisted for WebSecurityAgent
    mem_res = client.get(
        "/api/v1/reasoning/agents/WebSecurityAgent/memory",
        headers=admin_token_headers,
    )
    assert mem_res.status_code == 200
    memories = mem_res.json()
    assert len(memories) >= 1
    assert memories[0]["challenge_id"] == challenge_id
