"""
============================================
Autonomous Solver End-to-End API & Workflow Tests (Phase 10)
============================================
Tests:
- End-to-end 6-node LangGraph autonomous solving workflow via /api/v1/solver/...
- Flag verification on real uploaded binary via Phase 6 sandbox execution
- Custom flag regex support
- Retry exhaustion & unverified flag safety (binary with no flag)
- Timeline, Verification, Write-up (Markdown/HTML/PDF), Stop, and Metrics endpoints
============================================
"""

import base64

from fastapi.testclient import TestClient


def _create_challenge_with_file(
    client: TestClient,
    headers: dict[str, str],
    title: str,
    category: str,
    filename: str,
    content: bytes,
) -> int:
    ch_res = client.post(
        "/api/v1/challenges",
        json={
            "title": title,
            "description": f"Autonomous solve test for {title}",
            "difficulty": "easy",
            "expected_category": category,
            "points": 150,
        },
        headers=headers,
    )
    assert ch_res.status_code == 201
    cid = ch_res.json()["data"]["id"]

    up_res = client.post(
        f"/api/v1/challenges/{cid}/upload",
        files=[("files", (filename, content, "application/octet-stream"))],
        headers=headers,
    )
    assert up_res.status_code == 200
    return cid


def test_autonomous_solver_end_to_end_solves_and_generates_writeup(
    client: TestClient,
    admin_token_headers: dict[str, str],
):
    cid = _create_challenge_with_file(
        client,
        admin_token_headers,
        title="Reverse Flag Vault",
        category="reverse",
        filename="vault.bin",
        content=b"\x7fELF\x00\x00padding_bytes\x00HTB{auto_solver_phase10_success}\x00end",
    )

    start_res = client.post(
        f"/api/v1/solver/start/{cid}",
        json={"max_retries": 4},
        headers=admin_token_headers,
    )
    assert start_res.status_code == 200
    session = start_res.json()
    sid = session["id"]

    assert session["status"] == "SOLVED"
    assert session["verified_flag"] == "HTB{auto_solver_phase10_success}"
    assert session["tool_execution_count"] >= 1
    assert session["memory_updated"] is True
    assert len(session["timeline_events"]) >= 5

    # 1. GET session endpoint
    get_res = client.get(f"/api/v1/solver/{sid}", headers=admin_token_headers)
    assert get_res.status_code == 200
    assert get_res.json()["verified_flag"] == "HTB{auto_solver_phase10_success}"

    # 2. Timeline endpoint
    tl_res = client.get(f"/api/v1/solver/{sid}/timeline", headers=admin_token_headers)
    assert tl_res.status_code == 200
    tl = tl_res.json()
    assert len(tl["solution_steps"]) >= 2
    assert any(ev["step"] == "Finish" for ev in tl["timeline_events"])

    # 3. Verification endpoint
    ver_res = client.get(f"/api/v1/solver/{sid}/verification", headers=admin_token_headers)
    assert ver_res.status_code == 200
    ver = ver_res.json()
    assert ver["is_solved"] is True
    assert any(r["is_verified"] for r in ver["verifications"])

    # 4. Write-up endpoint (Markdown, HTML, PDF)
    wp_res = client.get(f"/api/v1/solver/{sid}/writeup", headers=admin_token_headers)
    assert wp_res.status_code == 200
    wp = wp_res.json()
    assert "HTB{auto_solver_phase10_success}" in wp["markdown_content"]
    assert "<h1>" in wp["html_content"]
    pdf_bytes = base64.b64decode(wp["pdf_base64"])
    assert pdf_bytes.startswith(b"%PDF-1.4")

    # 5. Metrics endpoint
    m_res = client.get("/api/v1/solver/metrics", headers=admin_token_headers)
    assert m_res.status_code == 200
    metrics = m_res.json()
    assert metrics["total_sessions"] >= 1
    assert metrics["solved_sessions"] >= 1
    assert metrics["sessions_with_writeups"] >= 1


def test_autonomous_solver_custom_flag_regex(
    client: TestClient,
    admin_token_headers: dict[str, str],
):
    cid = _create_challenge_with_file(
        client,
        admin_token_headers,
        title="Custom Regex Token",
        category="forensics",
        filename="capture.txt",
        content=b"log entry user=alice token=ACMECTF{custom_regex_found_2026}\n",
    )
    res = client.post(
        f"/api/v1/solver/start/{cid}",
        json={"custom_flag_patterns": [r"ACMECTF\{[A-Za-z0-9_]+\}"], "max_retries": 4},
        headers=admin_token_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "SOLVED"
    assert body["verified_flag"] == "ACMECTF{custom_regex_found_2026}"


def test_autonomous_solver_retry_exhaustion_without_false_positive(
    client: TestClient,
    admin_token_headers: dict[str, str],
):
    cid = _create_challenge_with_file(
        client,
        admin_token_headers,
        title="Empty Decoy Binary",
        category="reverse",
        filename="empty_decoy.bin",
        content=b"\x00\x01\x02\x03nothing_meaningful_here_at_all\x00",
    )
    res = client.post(
        f"/api/v1/solver/start/{cid}",
        json={"max_retries": 2},
        headers=admin_token_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] in {"RETRY_EXHAUSTED", "FAILED"}
    assert body["verified_flag"] is None
    assert body["retry_count"] == 2

    # Stop on already completed session should remain safe and idempotent
    stop_res = client.post(f"/api/v1/solver/{body['id']}/stop", headers=admin_token_headers)
    assert stop_res.status_code == 200
