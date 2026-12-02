"""
============================================
Success Verification Service (Phase 8)
============================================
Single responsibility: independently validates solution success using
verified tool outputs, flag patterns, challenge constraints, or user confirmation.
Never trusts unverified AI assertions.
============================================
"""

import hashlib
import re
from typing import Any

from app.reasoning.schemas import ExecutionObservation, VerificationOutcome

FLAG_REGEX = re.compile(
    r"(?:flag|ctf|htb|picoctf|thm)\{[A-Za-z0-9_\-!@#$%^&*()+=.?/:]{3,120}\}",
    re.IGNORECASE,
)


class SuccessVerificationService:
    """Performs independent verification of candidate CTF solutions."""

    @staticmethod
    def verify(
        observation: ExecutionObservation,
        challenge_metadata: dict[str, Any] | None = None,
        user_confirmed_flag: str | None = None,
        lab_response_verified: bool = False,
    ) -> VerificationOutcome:
        """
        Independently checks whether a valid solution has been observed and verified.
        """
        meta = challenge_metadata or {}

        # 1. Explicit User Confirmation
        if user_confirmed_flag:
            return VerificationOutcome(
                verification_method="USER_CONFIRMATION",
                is_verified=True,
                candidate_flag=user_confirmed_flag,
                evidence_reference="Confirmed directly by human operator.",
                verification_details={"source": "human_approval_endpoint"},
            )

        # 2. Extract candidate flags strictly from sandbox tool outputs (never AI speculation)
        parsed = observation.parsed_results or {}
        flag_candidates: list[str] = list(parsed.get("flag_candidates", []))

        for match in FLAG_REGEX.findall(observation.stdout or ""):
            if match not in flag_candidates:
                flag_candidates.append(match)

        # Challenge-specific SHA-256 flag validation if expected_flag_hash exists in metadata
        expected_hash = meta.get("expected_flag_sha256")
        if expected_hash and flag_candidates:
            for cand in flag_candidates:
                digest = hashlib.sha256(cand.encode("utf-8")).hexdigest()
                if digest == expected_hash:
                    return VerificationOutcome(
                        verification_method="CHALLENGE_VALIDATION",
                        is_verified=True,
                        candidate_flag=cand,
                        evidence_reference=f"Tool '{observation.tool_name}' stdout SHA-256 matched challenge hash.",
                        verification_details={"sha256": digest},
                    )
            return VerificationOutcome(
                verification_method="CHALLENGE_VALIDATION",
                is_verified=False,
                candidate_flag=flag_candidates[0],
                evidence_reference="Observed flag candidate did not match challenge SHA-256.",
                verification_details={"expected_hash": expected_hash},
            )

        # 3. Flag Pattern Validation strictly from non-failing sandbox output
        if observation.exit_code == 0 and flag_candidates:
            return VerificationOutcome(
                verification_method="FLAG_PATTERN",
                is_verified=True,
                candidate_flag=flag_candidates[0],
                evidence_reference=(
                    f"Independently extracted from '{observation.tool_name}' sandbox output "
                    f"(exit_code=0)."
                ),
                verification_details={"all_candidates": flag_candidates[:5]},
            )

        # 4. Authorized Lab Response Validation
        if lab_response_verified and observation.exit_code == 0:
            return VerificationOutcome(
                verification_method="LAB_RESPONSE",
                is_verified=True,
                candidate_flag=None,
                evidence_reference="Authorized lab target confirmed exploitability/validation.",
                verification_details={"tool": observation.tool_name},
            )

        # 5. Expected analytical output verification (only if explicit flag not required)
        if (
            observation.exit_code == 0
            and meta.get("verify_expected_output_only") is True
            and parsed.get("vulnerable") is True
        ):
            return VerificationOutcome(
                verification_method="EXPECTED_OUTPUT",
                is_verified=True,
                candidate_flag=None,
                evidence_reference=f"Tool '{observation.tool_name}' confirmed expected vulnerability marker.",
                verification_details={"parsed": parsed},
            )

        return VerificationOutcome(
            verification_method="FLAG_PATTERN",
            is_verified=False,
            candidate_flag=None,
            evidence_reference="No independently verified flag or confirmation observed in sandbox output.",
            verification_details={"exit_code": observation.exit_code},
        )
