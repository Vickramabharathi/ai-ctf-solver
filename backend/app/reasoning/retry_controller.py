"""
============================================
Retry Controller Component (Phase 8)
============================================
Single responsibility: enforces configurable retry limits, total reasoning
timeouts, exponential backoff, duplicate strategy suppression,
and human approval stop conditions.
============================================
"""

from app.core.config import settings
from app.reasoning.schemas import RetryDecision, StrategyCandidate


class RetryController:
    """Governs retry eligibility, backoff timing, and loop termination."""

    def __init__(
        self,
        max_retries: int | None = None,
        per_tool_timeout: int | None = None,
        total_timeout_seconds: int | None = None,
        backoff_initial: float | None = None,
        backoff_multiplier: float | None = None,
    ):
        self.max_retries = max_retries if max_retries is not None else settings.REASONING_MAX_RETRIES
        self.per_tool_timeout = (
            per_tool_timeout if per_tool_timeout is not None else settings.REASONING_PER_TOOL_TIMEOUT
        )
        self.total_timeout_seconds = (
            total_timeout_seconds
            if total_timeout_seconds is not None
            else settings.REASONING_TOTAL_TIMEOUT_SECONDS
        )
        self.backoff_initial = (
            backoff_initial if backoff_initial is not None else settings.REASONING_BACKOFF_INITIAL_SECONDS
        )
        self.backoff_multiplier = (
            backoff_multiplier
            if backoff_multiplier is not None
            else settings.REASONING_BACKOFF_MULTIPLIER
        )

    def compute_backoff(self, retry_count: int) -> float:
        """Calculates bounded exponential backoff delay in seconds."""
        if retry_count <= 0:
            return 0.0
        delay = self.backoff_initial * (self.backoff_multiplier ** (retry_count - 1))
        return round(min(10.0, delay), 3)

    def evaluate_next_step(
        self,
        current_retry_count: int,
        elapsed_seconds: float,
        next_strategy: StrategyCandidate | None,
        tried_signatures: set[str],
        needs_more_evidence: bool = False,
        approved_by_human: bool = False,
    ) -> RetryDecision:
        """Determines whether the reasoning loop may continue or must stop/pause."""
        # 1. Total reasoning timeout check
        if elapsed_seconds >= self.total_timeout_seconds:
            return RetryDecision(
                decision="STOP_TIMEOUT",
                should_continue=False,
                retry_count=current_retry_count,
                backoff_seconds=0.0,
                reason=(
                    f"Total reasoning timeout budget ({self.total_timeout_seconds}s) "
                    f"exceeded ({elapsed_seconds:.2f}s elapsed)."
                ),
            )

        # 2. Maximum retry limit check
        if current_retry_count >= self.max_retries:
            return RetryDecision(
                decision="STOP_MAX_RETRIES",
                should_continue=False,
                retry_count=current_retry_count,
                backoff_seconds=0.0,
                reason=f"Maximum retry limit ({self.max_retries}) reached.",
            )

        # 3. Alternative strategy availability & duplicate check
        if next_strategy is None:
            return RetryDecision(
                decision="STOP_DUPLICATE",
                should_continue=False,
                retry_count=current_retry_count,
                backoff_seconds=0.0,
                reason="All non-duplicate candidate strategies exhausted.",
            )

        if next_strategy.signature() in tried_signatures:
            return RetryDecision(
                decision="STOP_DUPLICATE",
                should_continue=False,
                retry_count=current_retry_count,
                backoff_seconds=0.0,
                reason=(
                    f"Duplicate strategy detected ({next_strategy.tool_name} "
                    f"[{next_strategy.signature()[:8]}]); blocked to avoid redundant loop."
                ),
            )

        # 4. Human approval checkpoint
        if next_strategy.requires_human_approval and not approved_by_human:
            return RetryDecision(
                decision="PAUSE_HUMAN_APPROVAL",
                should_continue=False,
                retry_count=current_retry_count,
                backoff_seconds=0.0,
                reason=(
                    f"Strategy tool '{next_strategy.tool_name}' carries risk level "
                    f"'{next_strategy.risk_level}' and requires human approval."
                ),
            )

        next_retry = current_retry_count + 1
        backoff = self.compute_backoff(next_retry)
        decision_tag = "REQUEST_MORE_EVIDENCE" if needs_more_evidence else "RETRY"

        return RetryDecision(
            decision=decision_tag,
            should_continue=True,
            retry_count=next_retry,
            backoff_seconds=backoff,
            reason=(
                f"Scheduling attempt #{next_retry + 1} with '{next_strategy.tool_name}' "
                f"(backoff={backoff}s)."
            ),
        )
