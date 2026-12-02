"""
============================================
Self-Correcting Scenarios A-H & API Integration Tests (Phase 8)
============================================
Explicitly covers every required Phase 8 test scenario:
A. First attempt succeeds
B. First attempt fails, second succeeds
C. Multiple attempts fail
D. Duplicate strategy is generated
E. Tool execution times out
F. Evidence is insufficient
G. Human approval is required (and resumed via /approve)
H. Maximum retry limit is reached
============================================
"""

import pytest
from fastapi.testclient import TestClient

from app.reasoning.schemas import ExecutionObservation, StrategyCandidate
from app.reasoning.workflow import build_self_correcting_graph


def _base_state(challenge_id: int = 1, max_retries: int = 3, **overrides) -> dict:
    state = {
        "challenge_id": challenge_id,
        "challenge_metadata": {
            "id": challenge_id,
            "title": "CrackMe ELF",
            "description": "Reverse engineer crackme ELF binary",
            "difficulty": "medium",
            "expected_category": "Reverse Engineering",
        },
        "workspace_metadata": {"files": [{"filename": "crackme.elf", "extension": "elf"}]},
        "evidence": {"summary": "ELF binary"},
        "target_file": "uploads/crackme.elf",
        "max_retries": max_retries,
        "per_tool_timeout": 30,
        "total_timeout_seconds": 120,
        "force_approval_tools": [],
        "require_human_approval_override": False,
        "approved_by_human": False,
        "stopped_by_user": False,
        "user_confirmed_flag": None,
        "started_monotonic": 0.0,
        "primary_domain": "Reverse Engineering",
        "specialist_tools": ["file", "strings", "readelf"],
        "current_attempt": 0,
        "retry_count": 0,
        "confidence_score": 0.7,
        "candidate_queue": [],
        "current_strategy": None,
        "tried_signatures": [],
        "strategy_records": [],
        "last_observation": None,
        "last_evaluation": None,
        "last_diagnosis": None,
        "last_verification": None,
        "last_retry_decision": None,
        "attempt_logs": [],
        "failure_logs": [],
        "reflection_logs": [],
        "retry_logs": [],
        "verification_logs": [],
        "final_status": "RUNNING",
        "verified_flag": None,
        "stop_reason": None,
        "route_signal": "START",
    }
    state.update(overrides)
    return state


@pytest.mark.asyncio
async def test_scenario_a_first_attempt_succeeds():
    async def executor(strategy: StrategyCandidate, timeout: int) -> ExecutionObservation:
        return ExecutionObservation(
            tool_name=strategy.tool_name,
            status="SUCCESS",
            exit_code=0,
            stdout="flag{scenario_a_first_try}",
            parsed_results={"flag_candidates": ["flag{scenario_a_first_try}"]},
            duration_ms=12,
        )

    graph = build_self_correcting_graph(executor)
    res = await graph.ainvoke(_base_state(), config={"configurable": {"thread_id": "scen-a"}})
    assert res["final_status"] == "SUCCEEDED"
    assert res["verified_flag"] == "flag{scenario_a_first_try}"
    assert res["current_attempt"] == 1
    assert len(res["failure_logs"]) == 0


@pytest.mark.asyncio
async def test_scenario_b_first_attempt_fails_second_succeeds():
    calls = 0

    async def executor(strategy: StrategyCandidate, timeout: int) -> ExecutionObservation:
        nonlocal calls
        calls += 1
        if calls == 1:
            return ExecutionObservation(
                tool_name=strategy.tool_name,
                status="FAILED",
                exit_code=1,
                stderr="unrecognized option",
                duration_ms=8,
            )
        return ExecutionObservation(
            tool_name=strategy.tool_name,
            status="SUCCESS",
            exit_code=0,
            stdout="Found hidden string: flag{scenario_b_recovered}",
            parsed_results={"flag_candidates": ["flag{scenario_b_recovered}"]},
            duration_ms=15,
        )

    graph = build_self_correcting_graph(executor)
    res = await graph.ainvoke(_base_state(), config={"configurable": {"thread_id": "scen-b"}})
    assert res["final_status"] == "SUCCEEDED"
    assert res["verified_flag"] == "flag{scenario_b_recovered}"
    assert res["current_attempt"] == 2
    assert len(res["failure_logs"]) == 1
    assert len(res["reflection_logs"]) == 1
    assert len(res["retry_logs"]) == 1


@pytest.mark.asyncio
async def test_scenario_c_and_h_multiple_failures_and_max_retry_limit():
    async def executor(strategy: StrategyCandidate, timeout: int) -> ExecutionObservation:
        return ExecutionObservation(
            tool_name=strategy.tool_name,
            status="FAILED",
            exit_code=2,
            stderr="binary damaged",
            duration_ms=5,
        )

    graph = build_self_correcting_graph(executor)
    # max_retries=2 -> Attempt 1 + Retry 1 + Retry 2 = 3 attempts max, then STOP_MAX_RETRIES
    res = await graph.ainvoke(_base_state(max_retries=2), config={"configurable": {"thread_id": "scen-ch"}})
    assert res["final_status"] == "RETRY_EXHAUSTED"
    assert res["current_attempt"] == 3
    assert len(res["failure_logs"]) == 3
    assert res["retry_logs"][-1]["decision"] == "STOP_MAX_RETRIES"


@pytest.mark.asyncio
async def test_scenario_d_duplicate_strategy_blocked():
    async def executor(strategy: StrategyCandidate, timeout: int) -> ExecutionObservation:
        return ExecutionObservation(
            tool_name=strategy.tool_name,
            status="SUCCESS",
            exit_code=0,
            stdout="",
            parsed_results={},
            duration_ms=5,
        )

    dup_cand = StrategyCandidate(
        domain="Reverse Engineering",
        tool_name="file",
        arguments=["-b"],
        target_file="uploads/crackme.elf",
        rationale="Already tried signature",
        expected_outcome="Test duplicate block",
    )
    state = _base_state(
        candidate_queue=[dup_cand.model_dump()],
        tried_signatures=[dup_cand.signature()],
    )
    graph = build_self_correcting_graph(executor)
    res = await graph.ainvoke(state, config={"configurable": {"thread_id": "scen-d"}})
    # The duplicate item should be flagged REJECTED_DUPLICATE without executing
    assert any(r["status"] == "REJECTED_DUPLICATE" for r in res["strategy_records"])


@pytest.mark.asyncio
async def test_scenario_e_tool_execution_timeout():
    calls = 0

    async def executor(strategy: StrategyCandidate, timeout: int) -> ExecutionObservation:
        nonlocal calls
        calls += 1
        if calls == 1:
            return ExecutionObservation(
                tool_name=strategy.tool_name,
                status="TIMED_OUT",
                exit_code=-1,
                stderr="Execution timed out after 30 seconds",
                timed_out=True,
                duration_ms=30000,
            )
        return ExecutionObservation(
            tool_name=strategy.tool_name,
            status="SUCCESS",
            exit_code=0,
            stdout="flag{after_timeout_pivot}",
            duration_ms=10,
        )

    graph = build_self_correcting_graph(executor)
    res = await graph.ainvoke(_base_state(), config={"configurable": {"thread_id": "scen-e"}})
    assert res["failure_logs"][0]["failure_category"] == "TIMEOUT_ERROR"
    assert res["final_status"] == "SUCCEEDED"
    assert res["verified_flag"] == "flag{after_timeout_pivot}"


@pytest.mark.asyncio
async def test_scenario_f_insufficient_evidence():
    calls = 0

    async def executor(strategy: StrategyCandidate, timeout: int) -> ExecutionObservation:
        nonlocal calls
        calls += 1
        if calls == 1:
            return ExecutionObservation(
                tool_name=strategy.tool_name,
                status="SUCCESS",
                exit_code=0,
                stdout="",
                parsed_results={},
                duration_ms=5,
            )
        return ExecutionObservation(
            tool_name=strategy.tool_name,
            status="SUCCESS",
            exit_code=0,
            stdout="flag{evidence_gathered_second_pass}",
            duration_ms=10,
        )

    graph = build_self_correcting_graph(executor)
    res = await graph.ainvoke(_base_state(), config={"configurable": {"thread_id": "scen-f"}})
    assert res["retry_logs"][0]["decision"] == "REQUEST_MORE_EVIDENCE"
    assert res["final_status"] == "SUCCEEDED"


def test_scenario_g_human_approval_and_api_lifecycle(
    client: TestClient,
    admin_token_headers: dict[str, str],
):
    # 1. Create Challenge & Upload File containing flag
    ch_res = client.post(
        "/api/v1/challenges",
        json={
            "title": "Human Gated Analysis",
            "description": "Analyze binary with human approval checkpoint.",
            "difficulty": "medium",
            "expected_category": "reverse",
            "points": 200,
        },
        headers=admin_token_headers,
    )
    assert ch_res.status_code == 201
    challenge_id = ch_res.json()["data"]["id"]

    upload_res = client.post(
        f"/api/v1/challenges/{challenge_id}/upload",
        files=[("files", ("gate.bin", b"\x7fELF\x00\x00flag{human_approved_flag}\x00", "application/octet-stream"))],
        headers=admin_token_headers,
    )
    assert upload_res.status_code == 200

    # 2. Start reasoning requiring human approval -> must pause in WAITING_APPROVAL
    start_res = client.post(
        f"/api/v1/reasoning/{challenge_id}/start",
        json={
            "initial_tool": "strings",
            "initial_arguments": ["-a"],
            "require_human_approval": True,
        },
        headers=admin_token_headers,
    )
    assert start_res.status_code == 200
    data = start_res.json()
    assert data["session"]["status"] == "WAITING_APPROVAL"
    session_id = data["session"]["id"]

    # 3. Approve via /approve endpoint -> resumes checkpointer & completes!
    approve_res = client.post(
        f"/api/v1/reasoning/{session_id}/approve",
        json={},
        headers=admin_token_headers,
    )
    assert approve_res.status_code == 200
    resumed = approve_res.json()
    assert resumed["session"]["status"] in ("SUCCEEDED", "RETRY_EXHAUSTED", "COMPLETED")
    assert len(resumed["attempts"]) >= 1

    # 4. Query Phase 8 endpoints (/session_id, /attempts, /failures, /strategies, /stop)
    get_res = client.get(f"/api/v1/reasoning/{session_id}", headers=admin_token_headers)
    assert get_res.status_code == 200

    att_res = client.get(f"/api/v1/reasoning/{session_id}/attempts", headers=admin_token_headers)
    assert att_res.status_code == 200
    assert len(att_res.json()) >= 1

    fail_res = client.get(f"/api/v1/reasoning/{session_id}/failures", headers=admin_token_headers)
    assert fail_res.status_code == 200

    strat_res = client.get(f"/api/v1/reasoning/{session_id}/strategies", headers=admin_token_headers)
    assert strat_res.status_code == 200
    assert len(strat_res.json()) >= 1

    # 5. Test manual stop on a new waiting session
    start2_res = client.post(
        f"/api/v1/reasoning/{challenge_id}/start",
        json={"initial_tool": "strings", "require_human_approval": True},
        headers=admin_token_headers,
    )
    sid2 = start2_res.json()["session"]["id"]
    stop_res = client.post(
        f"/api/v1/reasoning/{sid2}/stop",
        json={"reason": "Manual abort test"},
        headers=admin_token_headers,
    )
    assert stop_res.status_code == 200
    assert stop_res.json()["session"]["status"] == "STOPPED"
