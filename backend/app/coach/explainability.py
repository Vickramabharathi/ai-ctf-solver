"""
============================================
Explainability Engine (XAI) & Interactive Tutor (Phase 11)
============================================
Produces structured, evidence-grounded explanations tailored to:
- Difficulty Modes: beginner, intermediate, expert
- Guidance Styles: hints_only, step_by_step, interactive, qa, concept,
                   command, tool, mistakes, alternative
Strictly strips/prevents raw chain-of-thought exposure via MemorySecurityService.
============================================
"""

from __future__ import annotations

from typing import Any

from app.memory.security import MemorySecurityService

VALID_DIFFICULTY_MODES = {"beginner", "intermediate", "expert"}
VALID_GUIDANCE_STYLES = {
    "hints_only",
    "step_by_step",
    "interactive",
    "qa",
    "concept",
    "command",
    "tool",
    "mistakes",
    "alternative",
}

CONCEPT_KNOWLEDGE: dict[str, dict[str, Any]] = {
    "Crypto": {
        "concepts": [
            "Modular Arithmetic",
            "Symmetric vs Asymmetric Encryption",
            "Padding Oracles",
            "Weak Keys/Exponents",
        ],
        "common_mistakes": [
            "Assuming base64 or hex encoding is cryptographic encryption.",
            "Forgetting to inspect PEM headers or small public exponents (e=3).",
        ],
        "alternatives": ["Use Python modular math scripts in sandbox", "Run hashid before brute-force checks"],
    },
    "Web Security": {
        "concepts": ["SQL Injection", "Cross-Site Scripting (XSS)", "Authentication Bypass", "IDOR"],
        "common_mistakes": [
            "Fuzzing endpoints blindly without inspecting response headers or parameters first.",
            "Confusing URL-encoding issues with server-side template injection.",
        ],
        "alternatives": ["Inspect HTML source and HTTP headers", "Verify parameter handling with targeted payloads"],
    },
    "Reverse Engineering": {
        "concepts": [
            "ELF/PE Binary Headers",
            "Control-Flow Graph Analysis",
            "Symbol & String Inspection",
            "Calling Conventions",
        ],
        "common_mistakes": [
            "Jumping straight into heavy disassembly before checking file metadata and printable strings.",
            "Misinterpreting endianness during stack string reconstruction.",
        ],
        "alternatives": [
            "Use readelf -h/-S to inspect suspicious sections",
            "Disassemble main/check functions via objdump",
        ],
    },
    "Forensics": {
        "concepts": [
            "Magic Bytes & File Carving",
            "Packet Stream Reconstruction",
            "Metadata Artifacts",
            "Timeline Correlation",
        ],
        "common_mistakes": [
            "Trusting file extensions instead of magic headers via file/binwalk.",
            "Missing appended payloads after EOF markers.",
        ],
        "alternatives": ["Run binwalk -B to carve embedded archives", "Use exiftool and tshark stream filtering"],
    },
    "Binary Exploitation": {
        "concepts": [
            "NX / PIE / Stack Canary / RELRO Mitigations",
            "Stack Buffer Overflows",
            "Format String Leaks",
            "ROP Chains",
        ],
        "common_mistakes": [
            "Writing shellcode payloads without checking whether NX is enabled.",
            "Ignoring PIE base randomization when computing gadget offsets.",
        ],
        "alternatives": [
            "Check binary protections with pwntools checksec",
            "Audit dangerous libc sinks via objdump/strings",
        ],
    },
    "Steganography": {
        "concepts": ["LSB Embedding", "EXIF/Chunk Metadata", "Polyglot Archives", "Spectral Analysis"],
        "common_mistakes": [
            "Re-encoding suspected carrier images, which destroys LSB payloads.",
            "Overlooking trailing ZIP headers inside JPEG/PNG containers.",
        ],
        "alternatives": ["Inspect metadata with exiftool", "Check for appended archives using binwalk"],
    },
    "OSINT": {
        "concepts": ["Passive Reconnaissance", "Metadata & Certificate Pivoting", "SOCMINT Verification"],
        "common_mistakes": [
            "Overlooking EXIF GPS/author tags in public assets.",
            "Failing to corroborate single-source claims.",
        ],
        "alternatives": ["Cross-verify usernames/domains across artifacts", "Inspect DNS/WHOIS/metadata markers"],
    },
    "Miscellaneous": {
        "concepts": ["Encoding Chains", "Custom Scripting & Automation", "Layered Containers"],
        "common_mistakes": [
            "Applying only single-pass decoding on nested encodings.",
            "Skipping basic file signature identification.",
        ],
        "alternatives": ["Inspect container magic bytes with file", "Search for structured tokens with strings"],
    },
}


class ExplainabilityEngine:
    """
    Constructs grounded XAI explanations and adaptive coaching messages
    strictly backed by tool outputs, RAG hits, and verified reasoning summaries.
    """

    @staticmethod
    def _clean(text: str) -> str:
        return MemorySecurityService.strip_or_reject_cot(text or "")

    @classmethod
    def _detect_intent(cls, question: str, guidance_style: str) -> str:
        q = (question or "").lower()
        if "why" in q and ("tool" in q or "choose" in q or "select" in q):
            return "why_tool"
        if "fail" in q or "wrong" in q or "previous strategy" in q:
            return "why_failed"
        if "command" in q or "flag" in q and "argument" in q:
            return "explain_command"
        if "exploit" in q or "payload" in q:
            return "explain_exploit"
        if "vulnerab" in q or "weakness" in q or "cwe" in q:
            return "explain_vulnerability"
        if "another" in q or "alternative" in q or "different" in q:
            return "alternative"
        if guidance_style in VALID_GUIDANCE_STYLES:
            return guidance_style
        return "interactive"

    @classmethod
    def build_xai_explanation(
        cls,
        category: str,
        question: str,
        difficulty_mode: str,
        guidance_style: str,
        evidence_items: list[str],
        tool_outputs: list[dict[str, Any]],
        confidence_score: float,
        failure_notes: list[str] | None = None,
        rag_context: str = "",
        challenge_title: str = "Active Challenge",
    ) -> dict[str, Any]:
        mode = difficulty_mode.lower() if difficulty_mode.lower() in VALID_DIFFICULTY_MODES else "beginner"
        style = guidance_style.lower() if guidance_style.lower() in VALID_GUIDANCE_STYLES else "interactive"
        intent = cls._detect_intent(question, style)
        domain_info = CONCEPT_KNOWLEDGE.get(category, CONCEPT_KNOWLEDGE["Miscellaneous"])

        evidence_used = [cls._clean(e) for e in evidence_items if e][:6]
        if not evidence_used:
            evidence_used = [f"Challenge metadata & category baseline for {category} ({challenge_title})."]

        supporting_tools: list[dict[str, Any]] = []
        primary_tool = "strings"
        for t in tool_outputs[:5]:
            tname = str(t.get("tool_name", "unknown"))
            if supporting_tools == []:
                primary_tool = tname
            supporting_tools.append(
                {
                    "tool_name": tname,
                    "status": str(t.get("status", "UNKNOWN")),
                    "exit_code": t.get("exit_code", 0),
                    "summary": cls._clean(str(t.get("summary", ""))),
                }
            )

        if intent == "why_tool":
            decision_summary = (
                f"Selected '{primary_tool}' for {challenge_title} ({category}) because it surfaces "
                f"high-signal static artifacts quickly with minimal execution overhead inside the sandbox."
            )
        elif intent == "why_failed":
            fail_ctx = "; ".join(failure_notes or []) or "no verified flag/IOC signal returned within retry budget."
            decision_summary = (
                f"The prior strategy underperformed because {cls._clean(fail_ctx)}. "
                f"Switching to a complementary {category} check avoids repeating identical failing steps."
            )
        elif intent == "explain_command":
            decision_summary = (
                f"Command analysis for '{primary_tool}': sandboxed read-only inspection extracts "
                f"structured headers or printable tokens without mutating the challenge binary."
            )
        elif intent in {"explain_exploit", "explain_vulnerability"}:
            decision_summary = (
                f"Security principle focus ({category}): examine how trust boundaries, input validation, "
                f"or weak cryptographic assumptions expose secret state ({', '.join(domain_info['concepts'][:2])})."
            )
        elif intent == "alternative":
            decision_summary = (
                f"Alternative {category} approaches pivot away from '{primary_tool}' to complementary "
                f"verification tools: {'; '.join(domain_info['alternatives'])}."
            )
        else:
            decision_summary = (
                f"Coordinated {category} analysis on '{challenge_title}' combined {len(evidence_used)} "
                f"observed evidence indicator(s) and {len(supporting_tools)} sandboxed tool check(s)."
            )

        risk_assessment = (
            "LOW RISK (Read-Only Sandbox): All automated inspection executes strictly inside isolated, "
            "non-destructive containers within authorized CTF workspace boundaries."
        )

        learning_notes = list(domain_info["concepts"])
        if failure_notes:
            learning_notes.append(f"Diagnostic takeaway: {cls._clean(failure_notes[0])}")
        if rag_context:
            learning_notes.append("Prior solved-challenge memory patterns reinforced this decision path.")

        return {
            "decision_summary": cls._clean(decision_summary),
            "evidence_used": evidence_used,
            "confidence_score": round(max(0.05, min(0.99, float(confidence_score))), 3),
            "supporting_tool_outputs": supporting_tools,
            "alternative_approaches": list(domain_info["alternatives"]),
            "common_mistakes": list(domain_info["common_mistakes"]),
            "risk_assessment": risk_assessment,
            "learning_notes": [cls._clean(n) for n in learning_notes[:5]],
            "difficulty_mode": mode,
            "guidance_style": style,
            "concepts_involved": list(domain_info["concepts"]),
        }

    @classmethod
    def render_coach_message(
        cls,
        xai: dict[str, Any],
        category: str,
        question: str,
        difficulty_mode: str,
        guidance_style: str,
    ) -> str:
        """Format adaptive human-readable tutoring guidance aligned to mode and style."""
        mode = xai["difficulty_mode"]
        style = xai["guidance_style"]
        concepts = ", ".join(xai["concepts_involved"][:3])

        if style == "hints_only":
            return cls._clean(
                f"[Hint Only | {mode.title()} Mode]\n"
                f"Focus on {category} fundamentals ({concepts}). "
                f"Hint: {xai['alternative_approaches'][0]}. "
                f"Evidence checkpoint: {xai['evidence_used'][0]}."
            )

        if style == "mistakes":
            mistakes_txt = "\n".join(f"- {m}" for m in xai["common_mistakes"])
            return cls._clean(
                f"[Common Mistakes | {category}]\n{mistakes_txt}\n\n"
                f"Next safe step: {xai['alternative_approaches'][0]}."
            )

        if mode == "beginner":
            intro = (
                f"[Beginner Tutor | {category}]\n"
                f"In plain terms, {xai['decision_summary']}\n"
                f"Why it matters: Look for concrete evidence before guessing — here we observed: "
                f"{xai['evidence_used'][0]}.\n"
                f"Core concepts to learn: {concepts}.\n"
                f"Step-by-step practice tip: 1) {xai['alternative_approaches'][0]} "
                f"2) Avoid: {xai['common_mistakes'][0]}"
            )
            return cls._clean(intro)

        if mode == "expert":
            tools_txt = (
                ", ".join(
                    f"{t['tool_name']}(exit={t['exit_code']})"
                    for t in xai["supporting_tool_outputs"]
                )
                or "static-baseline"
            )
            return cls._clean(
                f"[Expert Analysis | {category} | Conf={xai['confidence_score']:.2f}]\n"
                f"Summary: {xai['decision_summary']}\n"
                f"Tool Telemetry: {tools_txt}\n"
                f"Pivots: {' | '.join(xai['alternative_approaches'])}\n"
                f"Focus Concepts: {concepts}"
            )

        # Intermediate default
        return cls._clean(
            f"[Intermediate Coach | {category}]\n"
            f"{xai['decision_summary']}\n"
            f"Key Evidence: {'; '.join(xai['evidence_used'][:2])}\n"
            f"Concepts: {concepts}\n"
            f"Recommended Alternative: {xai['alternative_approaches'][0]}"
        )
