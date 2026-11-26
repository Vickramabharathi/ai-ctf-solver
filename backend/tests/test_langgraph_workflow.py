"""
============================================
LangGraph Multi-Agent Workflow Tests
============================================
Verifies pipeline state transitions, node execution, and end-to-end graph compilation.
============================================
"""

import pytest

from app.agents.graph import build_classification_graph
from app.agents.nodes.classifier import classifier_agent_node
from app.agents.nodes.confidence_evaluator import confidence_evaluator_node
from app.agents.nodes.evidence_reader import evidence_reader_node
from app.agents.nodes.judge import judge_agent_node
from app.agents.nodes.specialist_selector import specialist_selector_node
from app.agents.nodes.store_result import store_result_node
from app.agents.nodes.strategy_planner import strategy_planner_node
from app.agents.state import ClassificationState
from app.ai.providers.mock_provider import MockLLMProvider


@pytest.fixture
def sample_state() -> ClassificationState:
    return {
        "challenge_id": 101,
        "challenge_title": "Advanced Keygen Challenge",
        "challenge_description": "Crack the license verification algorithm.",
        "files": [
            {
                "filename": "keygen.elf",
                "file_size": 45000,
                "mime_type": "application/x-executable",
                "extension": "elf",
                "sha256": "abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
            }
        ],
        "static_evidence": {
            "entropy": 6.85,
            "architecture": "x86_64",
            "stripped": True,
        },
        "iocs": [
            {
                "type": "FLAG",
                "value": "flag{test_license}",
                "severity": "CRITICAL",
                "context": "strings output",
            }
        ],
        "classifier_hypothesis": {},
        "confidence_score": 0.0,
        "confidence_breakdown": {},
        "judge_verdict": {},
        "primary_category": "Miscellaneous",
        "recommended_specialist": "MiscellaneousSpecialist",
        "solution_strategy": {},
        "reasoning_steps": [],
        "prompt_logs": [],
        "usage_logs": [],
        "total_tokens": 0,
        "total_cost_usd": 0.0,
        "errors": [],
        "job_id": 1,
    }


@pytest.mark.asyncio
async def test_evidence_reader_node(sample_state: ClassificationState):
    updates = await evidence_reader_node(sample_state)
    assert len(updates["reasoning_steps"]) == 1
    assert updates["reasoning_steps"][0]["step_name"] == "evidence_reading"


@pytest.mark.asyncio
async def test_classifier_node(sample_state: ClassificationState):
    mock_llm = MockLLMProvider()
    updates = await classifier_agent_node(sample_state, llm=mock_llm)
    assert updates["primary_category"] == "Reverse Engineering"
    assert "classifier_hypothesis" in updates
    assert len(updates["reasoning_steps"]) == 1
    assert updates["total_tokens"] > 0


@pytest.mark.asyncio
async def test_confidence_evaluator_node(sample_state: ClassificationState):
    sample_state["classifier_hypothesis"] = {"confidence": 0.90}
    updates = await confidence_evaluator_node(sample_state)
    assert updates["confidence_score"] >= 0.70
    assert "calibrated_score" in updates["confidence_breakdown"]


@pytest.mark.asyncio
async def test_judge_node(sample_state: ClassificationState):
    mock_llm = MockLLMProvider()
    sample_state["classifier_hypothesis"] = {
        "category": "Reverse Engineering",
        "confidence": 0.92,
        "reasoning": "Executable binary detected",
    }
    updates = await judge_agent_node(sample_state, llm=mock_llm)
    assert updates["judge_verdict"]["verdict"] == "ACCEPT"
    assert updates["primary_category"] == "Reverse Engineering"


@pytest.mark.asyncio
async def test_specialist_selector_node(sample_state: ClassificationState):
    sample_state["primary_category"] = "Reverse Engineering"
    updates = await specialist_selector_node(sample_state)
    assert updates["recommended_specialist"] == "ReverseEngineeringSpecialist"


@pytest.mark.asyncio
async def test_strategy_planner_node(sample_state: ClassificationState):
    mock_llm = MockLLMProvider()
    sample_state["primary_category"] = "Reverse Engineering"
    updates = await strategy_planner_node(sample_state, llm=mock_llm)
    assert "solution_strategy" in updates
    assert len(updates["solution_strategy"]["phases"]) > 0


@pytest.mark.asyncio
async def test_store_result_node(sample_state: ClassificationState):
    sample_state["primary_category"] = "Reverse Engineering"
    updates = await store_result_node(sample_state)
    assert len(updates["reasoning_steps"]) == 1


@pytest.mark.asyncio
async def test_end_to_end_classification_pipeline(sample_state: ClassificationState):
    graph = build_classification_graph()
    final_state = await graph.ainvoke(sample_state)

    assert final_state["primary_category"] == "Reverse Engineering"
    assert final_state["confidence_score"] > 0.0
    assert final_state["judge_verdict"]["verdict"] == "ACCEPT"
    assert final_state["recommended_specialist"] == "ReverseEngineeringSpecialist"
    assert len(final_state["reasoning_steps"]) == 7
    assert len(final_state["prompt_logs"]) >= 3
    assert len(final_state["usage_logs"]) >= 3
    assert final_state["total_tokens"] > 0
