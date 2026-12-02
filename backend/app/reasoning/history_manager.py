"""
============================================
Reasoning History Manager (Phase 8)
============================================
Single responsibility: manages persistent audit trails across
ReasoningSession, ReasoningAttempt, FailureRecord, StrategyHistory,
ReflectionRecord, RetryHistory, and SuccessVerification.
============================================
"""

from app.database.models.failure_record import FailureRecord
from app.database.models.reasoning_attempt import ReasoningAttempt
from app.database.models.reflection_record import ReflectionRecord
from app.database.models.retry_history import RetryHistory
from app.database.models.strategy_history import StrategyHistory
from app.database.models.success_verification import SuccessVerification
from app.database.repositories.unit_of_work import AbstractUnitOfWork
from app.reasoning.schemas import (
    FailureDiagnosis,
    ReflectionSummary,
    RetryDecision,
    StrategyCandidate,
    VerificationOutcome,
)


class ReasoningHistoryManager:
    """Persists and queries every artifact of a self-correcting session."""

    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow

    async def record_strategy(
        self,
        session_id: int,
        attempt_number: int,
        strategy: StrategyCandidate,
        status: str,
    ) -> StrategyHistory:
        return await self.uow.strategy_history.create(
            session_id=session_id,
            attempt_number=attempt_number,
            strategy_signature=strategy.signature(),
            domain=strategy.domain,
            tool_name=strategy.tool_name,
            arguments=strategy.arguments,
            target_file=strategy.target_file,
            rationale=strategy.rationale,
            expected_outcome=strategy.expected_outcome,
            evidence_relevance=strategy.evidence_relevance,
            expected_success_prob=strategy.expected_success_prob,
            execution_cost=strategy.execution_cost,
            risk_level=strategy.risk_level,
            rank_score=strategy.rank_score,
            status=status,
        )

    async def record_attempt(
        self,
        session_id: int,
        attempt_number: int,
        strategy_id: int | None,
        strategy: StrategyCandidate,
        execution_job_id: int | None,
        status: str,
        result_summary: str,
        confidence_score: float,
        duration_ms: int,
    ) -> ReasoningAttempt:
        return await self.uow.reasoning_attempts.create(
            session_id=session_id,
            attempt_number=attempt_number,
            strategy_id=strategy_id,
            tool_name=strategy.tool_name,
            tool_args=strategy.arguments,
            target_file=strategy.target_file,
            execution_job_id=execution_job_id,
            status=status,
            result_summary=result_summary,
            confidence_score=confidence_score,
            duration_ms=duration_ms,
        )

    async def record_failure(
        self,
        session_id: int,
        attempt_id: int,
        diagnosis: FailureDiagnosis,
    ) -> FailureRecord:
        return await self.uow.failure_records.create(
            session_id=session_id,
            attempt_id=attempt_id,
            failure_category=diagnosis.failure_category,
            severity=diagnosis.severity,
            error_message=diagnosis.error_message,
            root_cause=diagnosis.root_cause,
            evidence_snapshot=diagnosis.evidence_snapshot,
        )

    async def record_reflection(
        self,
        session_id: int,
        attempt_id: int,
        reflection: ReflectionSummary,
    ) -> ReflectionRecord:
        return await self.uow.reflection_records.create(
            session_id=session_id,
            attempt_id=attempt_id,
            what_happened=reflection.what_happened,
            what_was_expected=reflection.what_was_expected,
            what_went_wrong=reflection.what_went_wrong,
            why_it_failed=reflection.why_it_failed,
            incorrect_assumptions=reflection.incorrect_assumptions,
            missing_information=reflection.missing_information,
            recommended_changes=reflection.recommended_changes,
            confidence_delta=reflection.confidence_delta,
        )

    async def record_retry(
        self,
        session_id: int,
        attempt_number: int,
        retry_decision: RetryDecision,
    ) -> RetryHistory:
        return await self.uow.retry_history.create(
            session_id=session_id,
            attempt_number=attempt_number,
            decision=retry_decision.decision,
            retry_count=retry_decision.retry_count,
            backoff_seconds=retry_decision.backoff_seconds,
            reason=retry_decision.reason,
        )

    async def record_verification(
        self,
        session_id: int,
        attempt_id: int | None,
        outcome: VerificationOutcome,
    ) -> SuccessVerification:
        return await self.uow.success_verifications.create(
            session_id=session_id,
            attempt_id=attempt_id,
            verification_method=outcome.verification_method,
            is_verified=outcome.is_verified,
            candidate_flag=outcome.candidate_flag,
            evidence_reference=outcome.evidence_reference,
            verification_details=outcome.verification_details,
        )
