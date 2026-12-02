"""
============================================
Unit, XAI, Skill Analytics, Recommendation & Report Tests (Phase 11)
============================================
"""

import base64
import time

from app.coach.analytics_engine import (
    SKILL_CATEGORIES,
    AdaptivePathGenerator,
    AnalyticsEngine,
    ReportExporter,
    SkillEvaluator,
    normalize_skill_category,
)
from app.coach.explainability import ExplainabilityEngine


def test_explainability_engine_modes_intents_and_cot_stripping():
    dirty_evidence = [
        "<think>secret hidden chain of thought</think> Observed strings match in vault.bin",
        "Internal chain-of-thought: should be redacted before student sees it",
    ]
    xai = ExplainabilityEngine.build_xai_explanation(
        category="Reverse Engineering",
        question="Why did the AI choose this tool?",
        difficulty_mode="beginner",
        guidance_style="hints_only",
        evidence_items=dirty_evidence,
        tool_outputs=[{"tool_name": "strings", "status": "SUCCESS", "exit_code": 0, "summary": "Extracted ASCII"}],
        confidence_score=0.91,
        failure_notes=["file heuristic lacked symbol details"],
        challenge_title="Vault Binary",
    )
    joined_evidence = " ".join(xai["evidence_used"])
    assert "<think>" not in joined_evidence
    assert "secret hidden chain of thought" not in joined_evidence
    assert "[VERIFIED_SUMMARY_ONLY]" in joined_evidence
    assert "strings" in xai["decision_summary"]
    assert xai["confidence_score"] == 0.91
    assert xai["difficulty_mode"] == "beginner"

    msg_hint = ExplainabilityEngine.render_coach_message(
        xai, "Reverse Engineering", "Why did the AI choose this tool?", "beginner", "hints_only"
    )
    assert "[Hint Only" in msg_hint

    msg_expert = ExplainabilityEngine.render_coach_message(
        ExplainabilityEngine.build_xai_explanation(
            category="Crypto",
            question="Give another solution.",
            difficulty_mode="expert",
            guidance_style="alternative",
            evidence_items=["Weak RSA e=3 modulus"],
            tool_outputs=[],
            confidence_score=0.85,
        ),
        "Crypto",
        "Give another solution.",
        "expert",
        "alternative",
    )
    assert "[Expert Analysis" in msg_expert


def test_skill_evaluator_and_adaptive_recommendations_all_8_domains():
    assert normalize_skill_category("reverse") == "Reverse Engineering"
    assert normalize_skill_category("crypto") == "Crypto"
    assert normalize_skill_category("pwn") == "Binary Exploitation"

    cat_perf = {c: {"attempts": 0, "solved": 0, "avg_confidence": 0.0, "solve_rate": 0.0} for c in SKILL_CATEGORIES}
    cat_perf["Reverse Engineering"] = {"attempts": 3, "solved": 3, "avg_confidence": 0.92, "solve_rate": 1.0}
    cat_perf["Crypto"] = {"attempts": 2, "solved": 0, "avg_confidence": 0.35, "solve_rate": 0.0}

    skills = SkillEvaluator.evaluate(cat_perf)
    assert len(skills) == 8
    by_cat = {s["category"]: s for s in skills}
    assert by_cat["Reverse Engineering"]["skill_score"] > by_cat["Crypto"]["skill_score"]
    assert by_cat["Reverse Engineering"]["proficiency_level"] in {"Proficient", "Advanced"}

    recs = AdaptivePathGenerator.generate(skills=skills, weak_areas=["Crypto"], success_rate=0.6)
    assert len(recs) >= 4
    assert recs[0]["category"] == "Crypto"
    assert recs[0]["estimated_time_minutes"] > 0


def test_report_exporter_xss_safe_html_valid_pdf_and_latency():
    t0 = time.perf_counter()
    snapshot = AnalyticsEngine.compute_snapshot([], [], [])
    skills = SkillEvaluator.evaluate(snapshot["category_performance"])
    recs = AdaptivePathGenerator.generate(skills, snapshot["weak_areas"], snapshot["success_rate"])

    report = ReportExporter.build_report(
        report_type="weekly",
        username="<script>alert(1)</script>",
        snapshot=snapshot,
        skills=skills,
        recommendations=recs,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000

    assert "<script>alert(1)</script>" not in report["html_content"]
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in report["html_content"]
    assert "# Weekly Learning Summary" in report["markdown_content"]
    raw_pdf = base64.b64decode(report["pdf_base64"])
    assert raw_pdf.startswith(b"%PDF-1.4")
    assert b"%%EOF" in raw_pdf
    assert elapsed_ms < 250.0
