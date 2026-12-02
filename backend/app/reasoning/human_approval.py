"""
============================================
Human Approval Handler (Phase 8)
============================================
Single responsibility: governs human-in-the-loop checkpoints for
high-risk tools, sensitive operations, or manual operator stops.
============================================
"""

from app.core.config import settings
from app.reasoning.schemas import StrategyCandidate


class HumanApprovalHandler:
    """Evaluates approval policies for high-risk or manually gated strategies."""

    @staticmethod
    def requires_approval(
        strategy: StrategyCandidate,
        force_approval_tools: list[str] | None = None,
        pre_approved: bool = False,
    ) -> bool:
        """Returns True if human intervention is required before executing strategy."""
        if pre_approved:
            return False

        if strategy.requires_human_approval:
            return True

        risk_levels = {r.upper() for r in settings.REASONING_REQUIRE_HUMAN_APPROVAL_RISK_LEVELS}
        if strategy.risk_level.upper() in risk_levels:
            return True

        forced = {t.lower() for t in (force_approval_tools or [])}
        return strategy.tool_name.lower() in forced
