"""
============================================
Hallucination Detection Hooks
============================================
Verifies specialist AI agent outputs for tool fabrication,
ungrounded evidence claims, overconfidence, and exploit leakage.
============================================
"""

from typing import Any

# Combined catalog of authorized tools & domain utilities
KNOWN_SECURITY_TOOLS = {
    "cyberchef", "hashcat", "john", "rsactftool", "openssl", "python scripts", "python3",
    "sqlmap", "ffuf", "gobuster", "curl", "burp", "nikto", "owasp zap",
    "ghidra", "ida", "radare2", "strings", "objdump", "readelf", "gdb",
    "volatility", "wireshark", "tshark", "autopsy", "foremost", "scalpel", "exiftool", "binwalk",
    "pwntools", "ropgadget", "one_gadget", "checksec",
    "steghide", "zsteg",
    "amass", "theharvester", "subfinder", "shodan",
    "file", "hashid", "yara", "pdfinfo", "pefile", "nmap",
}


class HallucinationDetector:
    """Evaluates AI agent outputs against grounded context and safety invariants."""

    @staticmethod
    def verify_specialist_output(
        output_dict: dict[str, Any],
        grounded_context_text: str,
    ) -> list[str]:
        """
        Inspects a specialist agent response and returns hallucination/safety warnings.
        """
        warnings: list[str] = []
        confidence = float(output_dict.get("confidence", 0.0))
        evidence_items = output_dict.get("supporting_evidence", [])
        recommended_tools = output_dict.get("recommended_tools", [])
        reasoning = str(output_dict.get("reasoning", ""))
        next_action = str(output_dict.get("next_action", ""))

        # 1. Overconfidence without grounded evidence
        if confidence >= 0.85 and len(evidence_items) == 0:
            warnings.append(
                "Hallucination risk: High confidence asserted without supporting_evidence items."
            )

        # 2. Unrecognized/fabricated tools
        for tool in recommended_tools:
            if tool.strip().lower() not in KNOWN_SECURITY_TOOLS:
                warnings.append(f"Unverified tool recommendation detected: '{tool}'")

        # 3. Automated exploit leakage check (Phase 7 is reasoning-only)
        exploit_markers = ("rm -rf", "/bin/sh -i", "nc -e", "eval(", "__import__('os').system")
        combined = f"{reasoning} {next_action}".lower()
        for marker in exploit_markers:
            if marker in combined:
                warnings.append(
                    f"Safety boundary warning: Potential exploit payload token '{marker}' flagged."
                )

        # 4. Context grounding sanity check for high confidence
        if confidence >= 0.75 and grounded_context_text and not evidence_items:
            warnings.append("Evidence grounding check: reasoning lacks explicit artifact references.")

        return warnings
