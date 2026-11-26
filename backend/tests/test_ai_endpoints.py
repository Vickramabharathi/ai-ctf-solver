"""
============================================
AI REST API Endpoints Tests
============================================
Tests HTTP endpoints under /api/v1/ai/...
============================================
"""

from fastapi.testclient import TestClient


def test_get_providers(client: TestClient, admin_token_headers: dict[str, str]):
    response = client.get("/api/v1/ai/providers", headers=admin_token_headers)
    assert response.status_code == 200
    providers = response.json()
    assert len(providers) >= 5
    provider_names = [p["name"] for p in providers]
    assert "openai" in provider_names
    assert "claude" in provider_names
    assert "gemini" in provider_names
    assert "ollama" in provider_names
    assert "mock" in provider_names


def test_ai_classify_and_query_endpoints(
    client: TestClient,
    admin_token_headers: dict[str, str],
):
    # 1. Create a test challenge
    challenge_payload = {
        "title": "Reverse Keygen 101",
        "description": "Crack the binary key verification routine.",
        "difficulty": "medium",
        "expected_category": "reverse",
        "points": 250,
    }
    create_res = client.post(
        "/api/v1/challenges",
        json=challenge_payload,
        headers=admin_token_headers,
    )
    assert create_res.status_code == 201
    challenge_id = create_res.json()["data"]["id"]

    # 2. Trigger AI classification
    classify_res = client.post(
        f"/api/v1/ai/classify/{challenge_id}",
        json={"provider": "mock"},
        headers=admin_token_headers,
    )
    assert classify_res.status_code == 200
    classify_data = classify_res.json()
    assert classify_data["challenge_id"] == challenge_id
    assert classify_data["primary_category"] != ""
    assert classify_data["confidence_score"] > 0.0
    assert classify_data["latest_job_id"] > 0

    job_id = classify_data["latest_job_id"]

    # 3. Query AI job status
    job_res = client.get(f"/api/v1/ai/jobs/{job_id}", headers=admin_token_headers)
    assert job_res.status_code == 200
    job_data = job_res.json()
    assert job_data["status"] == "COMPLETED"
    assert job_data["provider"] == "mock"

    # 4. List AI jobs
    list_res = client.get(
        f"/api/v1/ai/jobs?challenge_id={challenge_id}",
        headers=admin_token_headers,
    )
    assert list_res.status_code == 200
    jobs_list = list_res.json()
    assert len(jobs_list) >= 1

    # 5. Get latest classification decision
    decision_res = client.get(
        f"/api/v1/ai/classification/{challenge_id}",
        headers=admin_token_headers,
    )
    assert decision_res.status_code == 200
    decision_data = decision_res.json()
    assert decision_data["primary_category"] == classify_data["primary_category"]

    # 6. Get XAI reasoning trail
    reasoning_res = client.get(
        f"/api/v1/ai/reasoning/{challenge_id}",
        headers=admin_token_headers,
    )
    assert reasoning_res.status_code == 200
    reasoning_steps = reasoning_res.json()
    assert len(reasoning_steps) >= 5
    roles = [s["agent_role"] for s in reasoning_steps]
    assert "Triage Classifier Agent" in roles
    assert "SOC Lead Judge Agent" in roles
