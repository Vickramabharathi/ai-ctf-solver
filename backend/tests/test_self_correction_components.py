"""
============================================
Self-Correcting Reasoning Component Unit Tests (Phase 8)
============================================
Tests ResultEvaluator, FailureAnalyzer, ReflectionAgent,
StrategyOptimizer, RetryController, and SuccessVerificationService.
============================================
"""

import hashlib

import pytest

from app.reasoning.failure_analyzer import FailureAnalyzer
from app.reasoning.reflection_agent import ReflectionAgent
from app.reasoning.result_evaluator import ResultEvaluator
from app.reasoning.retry_controller import RetryController
from app.reasoning.schemas import ExecutionObservation, StrategyCandidate
from app.reasoning.strategy_optimizer import StrategyOptimizer
from app.reasoning.success_verifier import SuccessVerificationService


def _sample_strategy(tool: str = "strings", risk: str = "LOW") -> StrategyCandidate:
    return StrategyCandidate(
        domain="Reverse Engineering",
        tool_name=tool,
        arguments=["-a"],
        target_file="uploads/bin.elf",
        rationale="Extract strings",
        expected_outcome="Find readable flag",
        risk_level=risk,
    )


def test_failure_analyzer_classifications():
    strat = _sample_strategy()

    # 1. Timeout
    obs_to = ExecutionObservation(
        tool_name="strings",
        status="TIMED_OUT",
        exit_code=-1,
        timed_out=True,
        stderr="Timed out",
    )
    ev_to = ResultEvaluator.evaluate(strat, obs_to)
    diag_to = FailureAnalyzer.analyze(strat, obs_to, ev_to)
    assert diag_to.failure_category == "TIMEOUT_ERROR"

    # 2. Incorrect parameters
    obs_param = ExecutionObservation(
        tool_name="strings",
        status="FAILED",
        exit_code=1,
        stderr="unrecognized arguments: --bad",
    )
    ev_param = ResultEvaluator.evaluate(strat, obs_param)
    diag_param = FailureAnalyzer.analyze(strat, obs_param, ev_param)
    assert diag_param.failure_category == "INCORRECT_PARAMETERS"

    # 3. Missing dependency
    obs_dep = ExecutionObservation(tool_name="binwalk", status="FAILED", exit_code=127, stderr="command not found")
    ev_dep = ResultEvaluator.evaluate(strat, obs_dep)
    diag_dep = FailureAnalyzer.analyze(strat, obs_dep, ev_dep)
    assert diag_dep.failure_category == "MISSING_DEPENDENCY"

    # 4. Empty results
    obs_empty = ExecutionObservation(tool_name="strings", status="SUCCESS", exit_code=0, stdout="", parsed_results={})
    ev_empty = ResultEvaluator.evaluate(strat, obs_empty)
    assert ev_empty.needs_more_evidence is True
    diag_empty = FailureAnalyzer.analyze(strat, obs_empty, ev_empty)
    assert diag_empty.failure_category == "EMPTY_RESULTS"


@pytest.mark.asyncio
async def test_reflection_agent_produces_concise_summary():
    strat = _sample_strategy()
    obs = ExecutionObservation(tool_name="strings", status="TIMED_OUT", exit_code=-1, timed_out=True)
    ev = ResultEvaluator.evaluate(strat, obs)
    diag = FailureAnalyzer.analyze(strat, obs, ev)

    ref = await ReflectionAgent.reflect(
        challenge_description="Crack ELF binary",
        strategy=strat,
        observation=obs,
        diagnosis=diag,
        supporting_evidence=[],
        previous_confidence=0.6,
    )
    assert "TIMEOUT_ERROR" in ref.what_went_wrong
    assert len(ref.recommended_changes) >= 1
    assert ref.confidence_delta < 0


def test_strategy_optimizer_avoids_duplicates_and_ranks():
    s1 = _sample_strategy("file")
    tried = {s1.signature()}
    alternatives = StrategyOptimizer.generate_alternatives(
        domain="Reverse Engineering",
        target_file="uploads/bin.elf",
        tried_signatures=tried,
        failures=[],
        reflections=[],
    )
    assert all(c.signature() not in tried for c in alternatives)
    assert len(alternatives) >= 2
    assert alternatives[0].rank_score >= alternatives[-1].rank_score


def test_retry_controller_limits_duplicates_and_timeouts():
    ctrl = RetryController(max_retries=2, total_timeout_seconds=100, backoff_initial=0.5, backoff_multiplier=2.0)
    assert ctrl.compute_backoff(1) == 0.5
    assert ctrl.compute_backoff(2) == 1.0

    strat = _sample_strategy("readelf")

    # Max retries reached
    d_max = ctrl.evaluate_next_step(2, 1.0, strat, set())
    assert not d_max.should_continue
    assert d_max.decision == "STOP_MAX_RETRIES"

    # Total timeout reached
    d_to = ctrl.evaluate_next_step(0, 120.0, strat, set())
    assert not d_to.should_continue
    assert d_to.decision == "STOP_TIMEOUT"

    # Duplicate blocked
    d_dup = ctrl.evaluate_next_step(0, 1.0, strat, {strat.signature()})
    assert not d_dup.should_continue
    assert d_dup.decision == "STOP_DUPLICATE"


def test_success_verifier_rejects_unverified_and_verifies_hash():
    # Failing tool output with flag string must NOT verify as solved
    obs_fail = ExecutionObservation(tool_name="strings", status="FAILED", exit_code=1, stdout="flag{fake}")
    v_fail = SuccessVerificationService.verify(obs_fail)
    assert v_fail.is_verified is False

    # Verified tool output matching expected SHA-256
    real_flag = "flag{verified_independent_solution}"
    expected_hash = hashlib.sha256(real_flag.encode("utf-8")).hexdigest()
    obs_ok = ExecutionObservation(tool_name="strings", status="SUCCESS", exit_code=0, stdout=f"Result: {real_flag}")
    v_ok = SuccessVerificationService.verify(
        obs_ok,
        challenge_metadata={"expected_flag_sha256": expected_hash},
    )
    assert v_ok.is_verified is True
    assert v_ok.verification_method == "CHALLENGE_VALIDATION"
    assert v_ok.candidate_flag == real_flag
