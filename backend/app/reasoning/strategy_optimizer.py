"""
============================================
Adaptive Strategy Optimizer (Phase 8)
============================================
Single responsibility: generates and ranks alternative solving strategies
from failures, reflections, specialist toolkits, and historical tool performance.
Prevents repeating failed strategies without justified modification.
============================================
"""


from app.reasoning.schemas import (
    FailureDiagnosis,
    ReflectionSummary,
    StrategyCandidate,
)
from app.tools.registry import ToolRegistry

# Ordered fallback progression per cybersecurity domain using registered Phase 6 tools
DOMAIN_TOOL_CHAINS: dict[str, list[tuple[str, list[str], str]]] = {
    "Reverse Engineering": [
        ("file", ["-b"], "Verify binary architecture and magic bytes"),
        ("strings", ["-a"], "Extract printable strings and embedded flag candidates"),
        ("readelf", ["-h", "-S"], "Inspect ELF headers and suspicious sections"),
        ("objdump", ["-d"], "Disassemble executable instructions"),
        ("binwalk", ["-B"], "Check for packed payloads or embedded archives"),
    ],
    "Cryptography": [
        ("strings", ["-a"], "Inspect plaintext parameters, PEM headers, or hashes"),
        ("hashid", ["-m"], "Identify digest algorithms and Hashcat modes"),
        ("file", ["-b"], "Verify key or encoded artifact format"),
        ("john", [], "Attempt bounded dictionary check on extracted digests"),
    ],
    "Web Security": [
        ("strings", ["-a"], "Scan source/artifacts for endpoints, queries, or secrets"),
        ("file", ["-b"], "Verify uploaded web artifact format"),
        ("gobuster", [], "Enumerate hidden web endpoints"),
        ("sqlmap", ["--batch"], "Test suspected SQL injection parameters"),
    ],
    "Forensics": [
        ("file", ["-b"], "Identify capture, image, or document type"),
        ("binwalk", ["-B"], "Detect embedded archives or polyglot payloads"),
        ("exiftool", ["-j"], "Extract metadata comments and hidden tags"),
        ("tshark", ["-c", "50"], "Inspect offline packet streams"),
        ("strings", ["-a"], "Search raw dump for clear indicators"),
    ],
    "Binary Exploitation": [
        ("pwntools", [], "Inspect NX, PIE, Canary, and RELRO mitigations"),
        ("readelf", ["-h", "-S"], "Check binary sections and entry point"),
        ("strings", ["-a"], "Locate format strings or command references"),
        ("objdump", ["-d"], "Inspect vulnerable function prologues"),
    ],
    "Steganography": [
        ("exiftool", ["-j"], "Inspect EXIF tags, comments, and trailing bytes"),
        ("binwalk", ["-B"], "Detect ZIP/hidden archives appended to images"),
        ("strings", ["-a"], "Search image payload for ASCII markers"),
        ("file", ["-b"], "Validate image container format"),
    ],
    "OSINT": [
        ("strings", ["-a"], "Extract domains, emails, and IOCs from intelligence files"),
        ("file", ["-b"], "Identify intelligence artifact structure"),
    ],
    "Misc": [
        ("file", ["-b"], "Classify unknown artifact format"),
        ("strings", ["-a"], "Scan artifact for printable clues or flags"),
        ("binwalk", ["-B"], "Detect nested compressed layers"),
        ("exiftool", ["-j"], "Inspect file metadata headers"),
    ],
}

RISK_PENALTY = {"LOW": 0.0, "MEDIUM": 0.08, "HIGH": 0.20, "CRITICAL": 0.35}


class StrategyOptimizer:
    """Ranks non-duplicate alternative strategies using evidence, cost, and risk."""

    @staticmethod
    def rank_strategy(
        candidate: StrategyCandidate,
        failure_count: int = 0,
    ) -> StrategyCandidate:
        """
        Computes weighted ranking score:
        0.40 * evidence_relevance + 0.35 * expected_success_prob - 0.15 * execution_cost - risk_penalty
        """
        risk_pen = RISK_PENALTY.get(candidate.risk_level.upper(), 0.1)
        history_pen = min(0.25, 0.05 * failure_count)
        score = (
            (0.40 * candidate.evidence_relevance)
            + (0.35 * candidate.expected_success_prob)
            - (0.15 * candidate.execution_cost)
            - risk_pen
            - history_pen
        )
        candidate.rank_score = round(max(0.01, min(0.99, score)), 3)
        return candidate

    @classmethod
    def generate_alternatives(
        cls,
        domain: str,
        target_file: str | None,
        tried_signatures: set[str],
        failures: list[FailureDiagnosis],
        reflections: list[ReflectionSummary],
        require_approval_risks: list[str] | None = None,
        specialist_tools: list[str] | None = None,
    ) -> list[StrategyCandidate]:
        """
        Generates ranked, non-duplicate alternative strategies suited to the domain,
        adjusting selection based on prior failures and reflection guidance.
        """
        approval_levels = {r.upper() for r in (require_approval_risks or ["HIGH", "CRITICAL"])}
        chain = DOMAIN_TOOL_CHAINS.get(domain, DOMAIN_TOOL_CHAINS["Misc"])
        failed_tools = {f.evidence_snapshot.get("tool") for f in failures if f.evidence_snapshot}
        reflection_notes = "; ".join(
            [c for r in reflections for c in r.recommended_changes][:2]
        )

        candidates: list[StrategyCandidate] = []
        # Ensure we include specialist recommendations if registered in ToolRegistry
        seen_tools: set[str] = set()
        combined_specs: list[tuple[str, list[str], str]] = list(chain)
        for t in specialist_tools or []:
            t_low = t.lower()
            if ToolRegistry.get(t_low) and all(x[0] != t_low for x in combined_specs):
                combined_specs.append((t_low, [], f"Execute specialist-recommended '{t_low}' analysis"))

        for idx, (tool_name, args, expected) in enumerate(combined_specs):
            if tool_name in seen_tools:
                continue
            seen_tools.add(tool_name)

            wrapper = ToolRegistry.get(tool_name)
            risk_level = wrapper.risk_level if wrapper else "LOW"
            timeout = wrapper.default_timeout if wrapper else 60
            exec_cost = round(min(0.9, timeout / 120.0), 2)

            # Avoid target_file when tool doesn't require one and target is None
            cand = StrategyCandidate(
                domain=domain,
                tool_name=tool_name,
                arguments=list(args),
                target_file=target_file,
                rationale=(
                    f"Step {idx + 1} in {domain} analytical chain. "
                    + (f"Adapted per reflection: {reflection_notes}" if reflection_notes else "")
                ).strip(),
                expected_outcome=expected,
                evidence_relevance=round(max(0.45, 0.90 - (0.08 * idx)), 2),
                expected_success_prob=round(max(0.35, 0.85 - (0.10 * idx)), 2),
                execution_cost=exec_cost,
                risk_level=risk_level,
                requires_human_approval=(risk_level.upper() in approval_levels),
            )

            sig = cand.signature()
            if sig in tried_signatures:
                continue  # Never repeat identical failed/tried strategy

            fail_penalty_count = 1 if tool_name in failed_tools else 0
            candidates.append(cls.rank_strategy(cand, failure_count=fail_penalty_count))

        candidates.sort(key=lambda c: c.rank_score, reverse=True)
        return candidates
