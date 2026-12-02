"""
============================================
Learning Analytics, Skill Evaluation, Adaptive Path & Report Exporter (Phase 11)
============================================
"""

from __future__ import annotations

import base64
import html
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

from app.solver.writeup_generator import _pdf_escape, _wrap_lines

SKILL_CATEGORIES: tuple[str, ...] = (
    "Crypto",
    "Web Security",
    "Reverse Engineering",
    "Forensics",
    "Binary Exploitation",
    "Steganography",
    "OSINT",
    "Miscellaneous",
)

_CATEGORY_ALIASES: dict[str, str] = {
    "crypto": "Crypto",
    "cryptography": "Crypto",
    "web": "Web Security",
    "web security": "Web Security",
    "re": "Reverse Engineering",
    "reverse": "Reverse Engineering",
    "reverse engineering": "Reverse Engineering",
    "forensics": "Forensics",
    "pwn": "Binary Exploitation",
    "binary exploitation": "Binary Exploitation",
    "stego": "Steganography",
    "steganography": "Steganography",
    "osint": "OSINT",
    "misc": "Miscellaneous",
    "miscellaneous": "Miscellaneous",
}


def normalize_skill_category(raw: str | None) -> str:
    cleaned = (raw or "Miscellaneous").strip().lower()
    return _CATEGORY_ALIASES.get(cleaned, "Miscellaneous")


class AnalyticsEngine:
    """Computes holistic personalized learning analytics from solver & study records."""

    @staticmethod
    def compute_snapshot(
        solved_sessions: list[Any],
        history_entries: list[Any],
        coaching_sessions: list[Any],
    ) -> dict[str, Any]:
        # Merge solved_challenges + learning_history smoothly without double-counting
        seen_sc_ids: set[int] = set()
        attempts: list[dict[str, Any]] = []

        for h in history_entries:
            if h.solved_challenge_id:
                seen_sc_ids.add(h.solved_challenge_id)
            attempts.append(
                {
                    "category": normalize_skill_category(h.category),
                    "solved": h.outcome == "SOLVED",
                    "duration_ms": int(h.solving_time_ms or 0),
                    "retry_count": int(h.retry_count or 0),
                    "confidence": float(h.confidence_score or 0.0),
                    "tools": list(h.tools_used or []),
                    "date": h.activity_date,
                }
            )

        for sc in solved_sessions:
            if sc.id in seen_sc_ids:
                continue
            dt = sc.created_at or datetime.now(UTC)
            tools = []
            if isinstance(sc.summary, dict):
                tools = list(sc.summary.get("tools_used", []))
            attempts.append(
                {
                    "category": normalize_skill_category(sc.category),
                    "solved": sc.status == "SOLVED",
                    "duration_ms": int(sc.total_duration_ms or 0),
                    "retry_count": int(sc.retry_count or 0),
                    "confidence": float(sc.confidence_score or 0.0),
                    "tools": tools,
                    "date": dt.strftime("%Y-%m-%d"),
                }
            )

        total_attempts = len(attempts)
        challenges_solved = sum(1 for a in attempts if a["solved"])
        success_rate = round(challenges_solved / total_attempts, 4) if total_attempts else 0.0
        avg_time = (
            int(sum(a["duration_ms"] for a in attempts) / total_attempts)
            if total_attempts
            else 0
        )
        avg_retry = (
            round(sum(a["retry_count"] for a in attempts) / total_attempts, 2)
            if total_attempts
            else 0.0
        )

        # Category-wise performance
        cat_stats: dict[str, dict[str, Any]] = {
            cat: {"attempts": 0, "solved": 0, "avg_confidence": 0.0, "solve_rate": 0.0}
            for cat in SKILL_CATEGORIES
        }
        conf_sums: dict[str, float] = defaultdict(float)
        tool_usage: dict[str, int] = defaultdict(int)
        daily_counts: dict[str, int] = defaultdict(int)
        monthly_counts: dict[str, int] = defaultdict(int)
        confidence_trends: list[dict[str, Any]] = []

        for idx, a in enumerate(attempts, start=1):
            cat = a["category"]
            cat_stats[cat]["attempts"] += 1
            if a["solved"]:
                cat_stats[cat]["solved"] += 1
            conf_sums[cat] += a["confidence"]
            for t in a["tools"]:
                if t:
                    tool_usage[str(t)] += 1
            date_str = str(a["date"] or datetime.now(UTC).strftime("%Y-%m-%d"))
            daily_counts[date_str] += 1
            monthly_counts[date_str[:7]] += 1
            confidence_trends.append(
                {
                    "index": idx,
                    "category": cat,
                    "confidence": round(a["confidence"], 3),
                    "solved": a["solved"],
                }
            )

        for cat, info in cat_stats.items():
            att = info["attempts"]
            if att > 0:
                info["solve_rate"] = round(info["solved"] / att, 4)
                info["avg_confidence"] = round(conf_sums[cat] / att, 3)

        distinct_days = sorted(daily_counts.keys())
        streak_days = max(1, len(distinct_days)) if (attempts or coaching_sessions) else 0

        # Weak vs Strong areas
        assessed = [(cat, info) for cat, info in cat_stats.items() if info["attempts"] > 0]
        weak_areas = [
            cat for cat, info in assessed if info["solve_rate"] < 0.65 or info["avg_confidence"] < 0.6
        ]
        strong_areas = [
            cat for cat, info in assessed if info["solve_rate"] >= 0.65 and info["avg_confidence"] >= 0.6
        ]
        if not weak_areas:
            weak_areas = [cat for cat, info in cat_stats.items() if info["attempts"] == 0][:3]

        return {
            "challenges_solved": challenges_solved,
            "total_attempts": total_attempts,
            "success_rate": success_rate,
            "avg_solving_time_ms": avg_time,
            "avg_retry_count": avg_retry,
            "learning_streak_days": streak_days,
            "total_coaching_sessions": len(coaching_sessions),
            "weak_areas": weak_areas,
            "strong_areas": strong_areas,
            "category_performance": cat_stats,
            "tool_usage_stats": dict(tool_usage),
            "confidence_trends": confidence_trends[-20:],
            "weekly_activity": [{"date": d, "count": daily_counts[d]} for d in distinct_days[-7:]],
            "monthly_activity": [
                {"month": m, "count": monthly_counts[m]} for m in sorted(monthly_counts.keys())[-6:]
            ],
        }


class SkillEvaluator:
    """Computes numeric skill scores (0-100) and proficiency tiers across all 8 domains."""

    @staticmethod
    def evaluate(category_performance: dict[str, Any]) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for cat in SKILL_CATEGORIES:
            info = category_performance.get(cat, {})
            attempts = int(info.get("attempts", 0))
            solved = int(info.get("solved", 0))
            solve_rate = float(info.get("solve_rate", 0.0))
            avg_conf = float(info.get("avg_confidence", 0.0))

            if attempts == 0:
                score = 20.0
                level = "Novice"
                recs = [f"Complete an introductory {cat} challenge to establish a baseline."]
            else:
                # Volume + accuracy + confidence blended score (0-100)
                volume_bonus = min(20.0, attempts * 5.0)
                score = round(min(100.0, 15.0 + (solve_rate * 45.0) + (avg_conf * 20.0) + volume_bonus), 1)
                if score >= 80.0:
                    level = "Advanced"
                    recs = [f"Tackle hard/insane {cat} scenarios and write exploit automation scripts."]
                elif score >= 60.0:
                    level = "Proficient"
                    recs = [f"Practice chained {cat} vulnerabilities under stricter time budgets."]
                elif score >= 40.0:
                    level = "Developing"
                    recs = [f"Review core {cat} failure reflections and practice medium labs."]
                else:
                    level = "Novice"
                    recs = [f"Study foundational {cat} concepts with Beginner Coach step-by-step mode."]

            results.append(
                {
                    "category": cat,
                    "skill_score": score,
                    "proficiency_level": level,
                    "challenges_attempted": attempts,
                    "challenges_solved": solved,
                    "avg_confidence": round(avg_conf, 3),
                    "recommendations": recs,
                }
            )
        return results


class AdaptivePathGenerator:
    """Generates personalized challenges, concepts, frequency, progression, and certifications."""

    _RESOURCES: dict[str, dict[str, Any]] = {
        "Crypto": {
            "concept": "Modular Arithmetic, RSA Small Exponent & AES Modes",
            "cert": "Applied Cryptography Track / HackTheBox Crypto Labs",
            "links": ["https://cryptohack.org/", "https://owasp.org/www-project-top-ten/"],
        },
        "Web Security": {
            "concept": "OWASP Top 10: SQLi, Auth Bypass, SSRF, XSS",
            "cert": "PortSwigger BSCP / HTB CBBH",
            "links": ["https://portswigger.net/web-security", "https://owasp.org/Top10/"],
        },
        "Reverse Engineering": {
            "concept": "ELF Sections, Symbol Inspection, Disassembly & Calling Conventions",
            "cert": "GREM / HTB Reverse Engineering Track",
            "links": ["https://guyinatuxedo.github.io/", "https://pwn.college/"],
        },
        "Forensics": {
            "concept": "Magic Bytes, File Carving, PCAP Streams & Memory Artifacts",
            "cert": "GCFA / Blue Team Level 1",
            "links": ["https://www.wireshark.org/docs/", "https://dfirmadness.com/"],
        },
        "Binary Exploitation": {
            "concept": "Stack Frames, NX/PIE/Canaries, Format Strings & ROP",
            "cert": "OSCP / OSED / pwn.college",
            "links": ["https://pwn.college/", "https://ir0nstone.gitbook.io/notes/"],
        },
        "Steganography": {
            "concept": "LSB Analysis, EXIF Metadata & Polyglot Containers",
            "cert": "CTF Forensics & Stego Fundamentals",
            "links": ["https://stylesuxx.github.io/steganography/"],
        },
        "OSINT": {
            "concept": "Metadata Pivoting, DNS/CT Logs & Verification Workflows",
            "cert": "OSINT Combine Academy / Bellingcat Guides",
            "links": ["https://osintframework.com/"],
        },
        "Miscellaneous": {
            "concept": "Layered Encodings, Scripting & Protocol Automation",
            "cert": "eJPT / CompTIA Security+",
            "links": ["https://picoctf.org/"],
        },
    }

    @classmethod
    def generate(
        cls,
        skills: list[dict[str, Any]],
        weak_areas: list[str],
        success_rate: float,
    ) -> list[dict[str, Any]]:
        recs: list[dict[str, Any]] = []
        target_difficulty = "hard" if success_rate >= 0.8 else ("medium" if success_rate >= 0.45 else "easy")
        cadence = "5 sessions/week (45 min)" if success_rate < 0.6 else "3 focused lab sessions/week (60 min)"

        prioritized_cats = list(dict.fromkeys(weak_areas + [s["category"] for s in skills]))[:4]
        for idx, cat in enumerate(prioritized_cats):
            meta = cls._RESOURCES.get(cat, cls._RESOURCES["Miscellaneous"])
            is_weak = cat in weak_areas
            priority = round(max(0.5, 0.96 - (idx * 0.1)), 2)

            recs.append(
                {
                    "category": cat,
                    "title": f"{'Reinforce' if is_weak else 'Advance'} {cat} ({target_difficulty.title()} Lab)",
                    "recommendation_type": "next_challenge",
                    "difficulty_target": target_difficulty,
                    "estimated_time_minutes": 45 if is_weak else 60,
                    "priority_score": priority,
                    "rationale": (
                        f"Selected based on {'identified gap' if is_weak else 'strong progression momentum'} "
                        f"in {cat}; practice cadence: {cadence}."
                    ),
                    "resource_links": meta["links"],
                }
            )
            if idx < 2:
                recs.append(
                    {
                        "category": cat,
                        "title": f"Concept & Cert Prep: {meta['concept']} -> {meta['cert']}",
                        "recommendation_type": "concept_review",
                        "difficulty_target": target_difficulty,
                        "estimated_time_minutes": 30,
                        "priority_score": round(max(0.45, priority - 0.05), 2),
                        "rationale": (
                            f"Review '{meta['concept']}' before advancing difficulty; aligns with {meta['cert']}."
                        ),
                        "resource_links": meta["links"],
                    }
                )
        return recs


class ReportExporter:
    """Renders Learning, Performance, Skill, Improvement, Weekly, and Monthly reports to MD/HTML/PDF."""

    @staticmethod
    def build_report(
        report_type: str,
        username: str,
        snapshot: dict[str, Any],
        skills: list[dict[str, Any]],
        recommendations: list[dict[str, Any]],
    ) -> dict[str, Any]:
        rtype = (report_type or "learning").lower()
        title_map = {
            "learning": f"Personalized Learning Report — {username}",
            "performance": f"CTF Solver Performance Report — {username}",
            "skill_assessment": f"8-Domain Skill Assessment — {username}",
            "improvement_plan": f"Adaptive Improvement Plan — {username}",
            "weekly": f"Weekly Learning Summary — {username}",
            "monthly": f"Monthly Learning Summary — {username}",
        }
        title = title_map.get(rtype, f"Learning Progress Report ({rtype}) — {username}")
        summary = (
            f"Solved {snapshot['challenges_solved']}/{snapshot['total_attempts']} challenges "
            f"(success rate {snapshot['success_rate']*100:.1f}%, streak {snapshot['learning_streak_days']} day(s)). "
            f"Strong areas: {', '.join(snapshot['strong_areas']) or 'Developing baseline'}. "
            f"Focus areas: {', '.join(snapshot['weak_areas']) or 'All domains balanced'}."
        )
        improvement_plan = [
            f"[{r['category']}] {r['title']} (~{r['estimated_time_minutes']}m): {r['rationale']}"
            for r in recommendations[:5]
        ] or ["Complete one challenge per category to calibrate adaptive skill baselines."]

        skills_md = "\n".join(
            f"- **{s['category']}**: {s['skill_score']}/100 ({s['proficiency_level']}, "
            f"{s['challenges_solved']}/{s['challenges_attempted']} solved)"
            for s in skills
        )
        plan_md = "\n".join(f"- {step}" for step in improvement_plan)

        markdown_content = (
            f"# {title}\n\n"
            f"## Executive Summary\n{summary}\n\n"
            f"## Key Metrics\n"
            f"- **Challenges Solved:** {snapshot['challenges_solved']} / {snapshot['total_attempts']}\n"
            f"- **Success Rate:** {snapshot['success_rate']*100:.1f}%\n"
            f"- **Average Solve Time:** {snapshot['avg_solving_time_ms']} ms\n"
            f"- **Average Retries:** {snapshot['avg_retry_count']}\n"
            f"- **Learning Streak:** {snapshot['learning_streak_days']} day(s)\n"
            f"- **Coaching Sessions:** {snapshot['total_coaching_sessions']}\n\n"
            f"## Skill Matrix\n{skills_md}\n\n"
            f"## Adaptive Improvement Plan\n{plan_md}\n"
        )

        esc = html.escape
        skills_li = "".join(
            f"<li><strong>{esc(s['category'])}</strong>: {s['skill_score']}/100 ({esc(s['proficiency_level'])})</li>"
            for s in skills
        )
        plan_li = "".join(f"<li>{esc(step)}</li>" for step in improvement_plan)
        html_content = (
            "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'/>"
            f"<title>{esc(title)}</title>"
            "<style>body{font-family:system-ui,sans-serif;max-width:880px;margin:2rem auto;padding:0 1rem;"
            "color:#0f172a;line-height:1.55;}h1,h2{border-bottom:1px solid #cbd5e1;padding-bottom:.25rem;}</style>"
            f"</head><body><h1>{esc(title)}</h1><p>{esc(summary)}</p>"
            f"<h2>Skill Matrix</h2><ul>{skills_li}</ul>"
            f"<h2>Adaptive Improvement Plan</h2><ul>{plan_li}</ul></body></html>"
        )

        plain_lines = _wrap_lines(markdown_content.replace("# ", "").replace("## ", ""), width=86)
        stream_cmds = ["BT", "/F1 10 Tf", "48 756 Td", "14 TL"]
        for line in plain_lines[:48]:
            stream_cmds.append(f"({_pdf_escape(line)}) Tj T*")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")

        objs = [
            b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
            b"2 0 obj\n<< /Type /Pages /Kids [4 0 R] /Count 1 >>\nendobj\n",
            b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
            b"4 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 3 0 R >> >> /Contents 5 0 R >>\nendobj\n",
            f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n",
        ]
        buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for obj in objs:
            offsets.append(len(buf))
            buf.extend(obj)
        xref_off = len(buf)
        buf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
        for off in offsets[1:]:
            buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
        buf.extend(
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_off}\n%%EOF\n".encode("ascii")
        )
        pdf_base64 = base64.b64encode(bytes(buf)).decode("ascii")

        return {
            "report_type": rtype,
            "title": title,
            "summary": summary,
            "metrics_snapshot": snapshot,
            "weak_areas": list(snapshot["weak_areas"]),
            "strong_areas": list(snapshot["strong_areas"]),
            "improvement_plan": improvement_plan,
            "markdown_content": markdown_content,
            "html_content": html_content,
            "pdf_base64": pdf_base64,
        }
