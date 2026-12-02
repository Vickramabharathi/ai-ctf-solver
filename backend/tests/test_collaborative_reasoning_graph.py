"""
============================================
Collaborative Multi-Agent LangGraph Workflow Tests (Phase 7)
============================================
Tests end-to-end collaborative reasoning, confidence calibration,
Judge conflict resolution, Planner strategy creation, and latency.
============================================
"""

import time

import pytest

from app.agents.reasoning_graph import (
    MultiAgentReasoningState,
    build_multi_agent_reasoning_graph,
)
from app.agents.specialists.base_expert import AgentRunTelemetry
from app.agents.specialists.judge_expert import JudgeExpertAgent


@pytest.mark.asyncio
async def test_collaborative_langgraph_crypto_consensus():
    graph = build_multi_agent_reasoning_graph()
    state: MultiAgentReasoningState = {
        "challenge_id": 10,
        "challenge_metadata": {
            "id": 10,
            "title": "Weak RSA Modulus",
            "description": "Given an RSA public key pem certificate and ciphertext, recover plaintext.",
            "difficulty": "medium",
            "expected_category": "Cryptography",
        },
        "workspace_metadata": {
            "files": [{"filename": "pubkey.pem", "extension": "pem"}]
        },
        "evidence": {
            "analysis_summary": "Detected RSA exponent e=3 and PEM certificate header.",
        },
        "tool_results": [
            {"tool": "hashid", "parsed_results": {"candidates": ["RSA"]}}
        ],
        "previous_decisions": [],
        "agent_memories": {},
        "target_agents": None,
        "provider_name": "mock",
        "model_name": None,
        "expert_telemetries": [],
        "confidence_assessments": [],
        "judge_decision": {},
        "final_plan": {},
        "total_tokens": 0,
        "security_warnings": [],
        "errors": [],
    }

    start = time.time()
    result = await graph.ainvoke(state)
    elapsed_ms = (time.time() - start) * 1000

    assert len(result["expert_telemetries"]) == 8
    assert len(result["confidence_assessments"]) == 8
    assert result["judge_decision"]["selected_agent"] == "CryptoAgent"
    assert result["judge_decision"]["selected_domain"] == "Cryptography"
    assert result["judge_decision"]["final_confidence"] >= 0.70
    assert len(result["final_plan"]["steps"]) >= 3
    assert result["final_plan"]["estimated_complexity"] == "MEDIUM"
    assert "automated exploitation is strictly disabled" in result["final_plan"]["safety_boundary"].lower()
    assert elapsed_ms < 5000


@pytest.mark.asyncio
async def test_judge_conflict_resolution_and_calibration():
    # Two competing specialists with close raw confidence; Forensics has deeper evidence
    t1 = AgentRunTelemetry.model_validate(
        {
            "domain": "Steganography",
            "latency_ms": 5,
            "tokens_used": 100,
            "output": {
                "agent": "SteganographyAgent",
                "confidence": 0.80,
                "reasoning": "Image present.",
                "supporting_evidence": ["PNG header"],
                "recommended_tools": ["ExifTool"],
                "next_action": "Inspect EXIF",
                "warnings": [],
                "estimated_success": 0.75,
            },
        }
    )
    t2 = AgentRunTelemetry.model_validate(
        {
            "domain": "Forensics",
            "latency_ms": 6,
            "tokens_used": 120,
            "output": {
                "agent": "ForensicsAgent",
                "confidence": 0.82,
                "reasoning": "PCAP and carved ZIP embedded in traffic.",
                "supporting_evidence": ["PCAP stream", "Carved archive", "Memory artifact"],
                "recommended_tools": ["Wireshark", "Binwalk", "Volatility"],
                "next_action": "Inspect HTTP objects",
                "warnings": [],
                "estimated_success": 0.80,
            },
        }
    )

    assessments, matrix = JudgeExpertAgent.calibrate_agents([t1, t2])
    judge = JudgeExpertAgent()
    decision, _ = await judge.adjudicate([t1, t2], assessments, matrix)

    assert decision.selected_agent == "ForensicsAgent"
    assert "Close contention" in decision.conflict_resolution or "ForensicsAgent" in decision.conflict_resolution
    assert len(decision.comparison_matrix) == 2
