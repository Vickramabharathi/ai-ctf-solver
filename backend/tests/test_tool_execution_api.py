"""
============================================
Tool Execution API Integration Tests
============================================
Tests endpoints under /api/v1/tools/...
- Registry catalog listing
- Sandbox execution & telemetry (jobs, results, logs, metrics, history)
- Security constraint violation rejection (command injection, forbidden flags, traversal)
============================================
"""

from fastapi.testclient import TestClient


def test_get_tools_registry(client: TestClient, admin_token_headers: dict[str, str]):
    res = client.get("/api/v1/tools/registry", headers=admin_token_headers)
    assert res.status_code == 200
    catalog = res.json()
    assert len(catalog) >= 20
    names = [t["name"] for t in catalog]
    assert "file" in names
    assert "strings" in names
    assert "readelf" in names
    assert "nmap" in names
    assert "pwntools" in names


def test_execute_tool_and_lifecycle(client: TestClient, admin_token_headers: dict[str, str]):
    # 1. Create Challenge
    ch_res = client.post(
        "/api/v1/challenges",
        json={
            "title": "Strings Flag Hunt",
            "description": "Find the secret flag in binary strings.",
            "difficulty": "easy",
            "expected_category": "reverse",
            "points": 100,
        },
        headers=admin_token_headers,
    )
    assert ch_res.status_code == 201
    challenge_id = ch_res.json()["data"]["id"]

    # 2. Upload sample binary file containing flag
    file_content = b"ELF Header\x00\x00flag{exec_engine_verified}\x00other data"
    upload_res = client.post(
        f"/api/v1/challenges/{challenge_id}/upload",
        files=[("files", ("target.bin", file_content, "application/octet-stream"))],
        headers=admin_token_headers,
    )
    assert upload_res.status_code == 200

    # 3. Execute 'strings' tool via API
    exec_res = client.post(
        "/api/v1/tools/execute",
        json={
            "challenge_id": challenge_id,
            "tool_name": "strings",
            "target_file": "uploads/target.bin",
            "arguments": ["-a"],
        },
        headers=admin_token_headers,
    )
    assert exec_res.status_code == 200
    result_data = exec_res.json()
    assert result_data["tool_name"] == "strings"
    assert result_data["status"] == "SUCCESS"
    assert "parsed_results" in result_data
    assert "recommendations" in result_data

    job_id = result_data["job_id"]

    # 4. Query job status
    job_res = client.get(f"/api/v1/tools/jobs/{job_id}", headers=admin_token_headers)
    assert job_res.status_code == 200
    assert job_res.json()["status"] == "COMPLETED"
    assert "strings" in job_res.json()["sanitized_command"]

    # 5. Query results endpoint
    res_query = client.get(f"/api/v1/tools/results/{job_id}", headers=admin_token_headers)
    assert res_query.status_code == 200
    assert res_query.json()["job_id"] == job_id

    # 6. Query logs and metrics endpoints
    logs_res = client.get(f"/api/v1/tools/logs/{job_id}", headers=admin_token_headers)
    assert logs_res.status_code == 200
    assert len(logs_res.json()) >= 1

    metrics_res = client.get(f"/api/v1/tools/metrics/{job_id}", headers=admin_token_headers)
    assert metrics_res.status_code == 200
    assert metrics_res.json()["memory_limit_mb"] > 0

    # 7. Query history endpoint
    hist_res = client.get(
        f"/api/v1/tools/history?challenge_id={challenge_id}",
        headers=admin_token_headers,
    )
    assert hist_res.status_code == 200
    history = hist_res.json()
    assert len(history) >= 1
    assert history[0]["tool_name"] == "strings"


def test_execute_tool_blocks_command_injection(
    client: TestClient, admin_token_headers: dict[str, str]
):
    # 1. Create Challenge
    ch_res = client.post(
        "/api/v1/challenges",
        json={
            "title": "Injection Test",
            "difficulty": "easy",
            "expected_category": "misc",
            "points": 50,
        },
        headers=admin_token_headers,
    )
    assert ch_res.status_code == 201
    challenge_id = ch_res.json()["data"]["id"]

    # 2. Attempt command injection
    bad_res = client.post(
        "/api/v1/tools/execute",
        json={
            "challenge_id": challenge_id,
            "tool_name": "strings",
            "arguments": ["; rm -rf /", "| cat /etc/passwd"],
        },
        headers=admin_token_headers,
    )
    assert bad_res.status_code == 400
    assert "Security Policy Rejection" in bad_res.json()["detail"]


def test_execute_tool_blocks_forbidden_tool_flags(
    client: TestClient, admin_token_headers: dict[str, str]
):
    ch_res = client.post(
        "/api/v1/challenges",
        json={
            "title": "Forbidden Flag Test",
            "difficulty": "easy",
            "expected_category": "web",
            "points": 50,
        },
        headers=admin_token_headers,
    )
    assert ch_res.status_code == 201
    challenge_id = ch_res.json()["data"]["id"]

    bad_res = client.post(
        "/api/v1/tools/execute",
        json={
            "challenge_id": challenge_id,
            "tool_name": "sqlmap",
            "arguments": ["--os-shell"],
        },
        headers=admin_token_headers,
    )
    assert bad_res.status_code == 400
    assert "explicitly forbidden" in bad_res.json()["detail"]


def test_execute_tool_blocks_path_traversal(
    client: TestClient, admin_token_headers: dict[str, str]
):
    ch_res = client.post(
        "/api/v1/challenges",
        json={
            "title": "Traversal Test",
            "difficulty": "easy",
            "expected_category": "misc",
            "points": 50,
        },
        headers=admin_token_headers,
    )
    assert ch_res.status_code == 201
    challenge_id = ch_res.json()["data"]["id"]

    # Attempt path traversal outside workspace
    bad_res = client.post(
        "/api/v1/tools/execute",
        json={
            "challenge_id": challenge_id,
            "tool_name": "file",
            "target_file": "../../etc/shadow",
        },
        headers=admin_token_headers,
    )
    assert bad_res.status_code == 400
    assert "Directory traversal" in bad_res.json()["detail"]
