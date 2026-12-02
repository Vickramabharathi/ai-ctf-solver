"""
============================================
Unit, Verification & Write-up Tests (Phase 10)
============================================
Tests:
- Configurable FlagDetector (default + custom regexes, safety)
- Multi-method AutonomousVerificationService (never trusts unverified AI guesses)
- WriteupGenerator (Markdown, XSS-escaped HTML, valid PDF 1.4 export)
- CompletionManager metrics & performance latency check
============================================
"""

import base64
import hashlib
import time

from app.reasoning.schemas import ExecutionObservation
from app.solver.flag_detector import FlagDetector
from app.solver.orchestrator_components import AutonomousVerificationService, CompletionManager
from app.solver.writeup_generator import WriteupDraft, WriteupGenerator


def test_flag_detector_default_and_custom_patterns():
    detector = FlagDetector(custom_patterns=[r"LABSEC\{[A-Za-z0-9_]+\}", r"[invalid(regex"])
    sources = {
        "strings:stdout": (
            "Noise lines\n"
            "flag{standard_alpha_123}\n"
            "HTB{hack_the_box_99}\n"
            "picoCTF{pico_sample}\n"
            "THM{tryhackme_room}\n"
            "LABSEC{custom_format_win}\n"
        )
    }
    matches = detector.scan_sources(sources)
    flags = {m.flag for m in matches}
    assert "flag{standard_alpha_123}" in flags
    assert "HTB{hack_the_box_99}" in flags
    assert "picoCTF{pico_sample}" in flags
    assert "THM{tryhackme_room}" in flags
    assert "LABSEC{custom_format_win}" in flags
    assert matches[0].flag == "LABSEC{custom_format_win}"


def test_verification_rejects_unverified_and_supports_all_methods():
    # 1. Non-zero exit code with string match MUST NOT mark solved
    failing_obs = ExecutionObservation(
        tool_name="strings",
        status="FAILED",
        exit_code=1,
        stdout="flag{fake_from_error}",
    )
    matches = FlagDetector().scan_text(failing_obs.stdout, source="strings:stdout")
    res_fail = AutonomousVerificationService.verify(failing_obs, matches)
    assert res_fail.is_verified is False

    # 2. Missing observation MUST NOT mark solved
    assert AutonomousVerificationService.verify(None, matches).is_verified is False

    # 3. CHALLENGE_VALIDATION via SHA-256 hash
    real_flag = "HTB{sha256_verified_win}"
    digest = hashlib.sha256(real_flag.encode("utf-8")).hexdigest()
    good_obs = ExecutionObservation(
        tool_name="strings",
        status="SUCCESS",
        exit_code=0,
        stdout=f"banner\n{real_flag}\n",
    )
    good_matches = FlagDetector().scan_text(good_obs.stdout, source="strings:stdout")
    res_sha = AutonomousVerificationService.verify(
        good_obs,
        good_matches,
        challenge_metadata={"expected_flag_sha256": digest},
    )
    assert res_sha.is_verified is True
    assert res_sha.verification_method == "CHALLENGE_VALIDATION"
    assert res_sha.candidate_flag == real_flag

    # 4. PLATFORM_RESPONSE
    res_plat = AutonomousVerificationService.verify(
        good_obs,
        good_matches,
        platform_response_verified=True,
    )
    assert res_plat.is_verified is True
    assert res_plat.verification_method == "PLATFORM_RESPONSE"

    # 5. USER_CONFIRMATION
    res_user = AutonomousVerificationService.verify(
        None,
        [],
        user_confirmed_flag="picoCTF{operator_confirmed}",
    )
    assert res_user.is_verified is True
    assert res_user.verification_method == "USER_CONFIRMATION"


def test_writeup_generator_markdown_html_xss_and_valid_pdf_and_latency():
    t0 = time.perf_counter()
    draft = WriteupDraft(
        challenge_id=42,
        title="Buffer <script>alert(1)</script> Intro",
        executive_summary="Recovered flag reliably.",
        category="Binary Exploitation",
        difficulty="easy",
        evidence_collected=["Found ELF header", "Matched flag{clean_win}"],
        reasoning_summary="Inspected binary strings via Phase 6 sandbox.",
        tool_executions=[
            {
                "tool_name": "strings",
                "status": "SUCCESS",
                "exit_code": 0,
                "execution_time_ms": 18,
                "summary": "Extracted printable strings",
            }
        ],
        results_summary="Verified flag.",
        verified_flag="flag{clean_win}",
        lessons_learned=["Check strings early."],
        recommendations=["Strip debug symbols cleanly."],
    )
    gen = WriteupGenerator()
    md = gen.render_markdown(draft)
    html_doc = gen.render_html(draft)
    pdf_b64 = gen.render_pdf_base64(draft)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    assert "# Buffer <script>alert(1)</script> Intro" in md
    assert "## Verified Flag" in md
    assert "`flag{clean_win}`" in md

    assert "<script>alert(1)</script>" not in html_doc
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_doc

    raw_pdf = base64.b64decode(pdf_b64)
    assert raw_pdf.startswith(b"%PDF-1.4")
    assert b"%%EOF" in raw_pdf
    assert elapsed_ms < 250.0


def test_completion_manager_metrics_computation():
    metrics = CompletionManager.build_metrics(
        is_solved=True,
        total_duration_ms=420,
        retry_count=1,
        rag_memories_used=2,
        tool_execution_count=2,
        verification_verified=True,
        evidence_count=3,
        has_reasoning_summary=True,
    )
    assert metrics["solve_rate"] == 1.0
    assert metrics["solving_time_ms"] == 420
    assert metrics["verification_accuracy"] == 1.0
    assert metrics["explanation_completeness"] == 1.0
