"""
============================================
Structured Write-up Generator & Exporter (Phase 10)
============================================
Generates structured, explainable CTF write-ups from verified solver
evidence (never storing private chain-of-thought) and exports them to
Markdown, standalone HTML, and pure-Python PDF 1.4 without heavy deps.
============================================
"""

from __future__ import annotations

import base64
import html
from dataclasses import dataclass, field
from typing import Any


@dataclass
class WriteupDraft:
    """Structured content backing a generated Challenge Write-up."""

    challenge_id: int
    title: str
    executive_summary: str
    category: str
    difficulty: str
    evidence_collected: list[str] = field(default_factory=list)
    reasoning_summary: str = ""
    tool_executions: list[dict[str, Any]] = field(default_factory=list)
    results_summary: str = ""
    verified_flag: str | None = None
    lessons_learned: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)


def _pdf_escape(text: str) -> str:
    """Escape text for PDF literal strings using ASCII-safe printable chars."""
    ascii_safe = text.encode("ascii", errors="replace").decode("ascii")
    return ascii_safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_lines(text: str, width: int = 88) -> list[str]:
    """Word-wrap paragraphs cleanly for plain-text and PDF rendering."""
    lines: list[str] = []
    for raw_line in (text or "").splitlines() or [""]:
        stripped = raw_line.rstrip()
        if len(stripped) <= width:
            lines.append(stripped)
            continue
        words = stripped.split(" ")
        current = ""
        for word in words:
            if not current:
                current = word
            elif len(current) + 1 + len(word) <= width:
                current = f"{current} {word}"
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
    return lines


class WriteupGenerator:
    """Generates structured write-ups plus Markdown, HTML, and PDF exports."""

    def render_markdown(self, draft: WriteupDraft) -> str:
        """Render the WriteupDraft as clean GitHub-flavored Markdown."""
        evidence_md = (
            "\n".join(f"- {item}" for item in draft.evidence_collected)
            if draft.evidence_collected
            else "- No artifacts collected."
        )
        tools_md = (
            "\n".join(
                f"- `{t.get('tool_name', 'unknown')}` (status={t.get('status', 'UNKNOWN')}, "
                f"exit_code={t.get('exit_code', 'N/A')}, duration={t.get('execution_time_ms', 0)} ms): "
                f"{t.get('summary', 'Executed inside isolated sandbox.')}"
                for t in draft.tool_executions
            )
            if draft.tool_executions
            else "- No sandbox tool executions recorded."
        )
        lessons_md = (
            "\n".join(f"- {item}" for item in draft.lessons_learned)
            if draft.lessons_learned
            else "- Review artifact metadata and static indicators first."
        )
        recs_md = (
            "\n".join(f"- {item}" for item in draft.recommendations)
            if draft.recommendations
            else "- Keep analysis scoped to authorized lab targets."
        )
        flag_display = f"`{draft.verified_flag}`" if draft.verified_flag else "_Not verified / None_"

        return (
            f"# {draft.title}\n\n"
            f"## Executive Summary\n{draft.executive_summary}\n\n"
            f"## Challenge Overview\n"
            f"- **Challenge ID:** {draft.challenge_id}\n"
            f"- **Category:** {draft.category}\n"
            f"- **Difficulty:** {draft.difficulty}\n\n"
            f"## Category & Difficulty\n"
            f"{draft.category} ({draft.difficulty})\n\n"
            f"## Evidence Collected\n{evidence_md}\n\n"
            f"## Reasoning Summary\n{draft.reasoning_summary}\n\n"
            f"## Approved Tool Executions\n{tools_md}\n\n"
            f"## Results\n{draft.results_summary}\n\n"
            f"## Verified Flag\n{flag_display}\n\n"
            f"## Lessons Learned\n{lessons_md}\n\n"
            f"## Recommendations\n{recs_md}\n"
        )

    def render_html(self, draft: WriteupDraft) -> str:
        """Render an XSS-escaped standalone HTML write-up document."""
        esc = html.escape
        evidence_li = "".join(f"<li>{esc(item)}</li>" for item in draft.evidence_collected)
        tools_li = "".join(
            f"<li><code>{esc(str(t.get('tool_name', 'unknown')))}</code> "
            f"(status={esc(str(t.get('status', 'UNKNOWN')))}, "
            f"exit={esc(str(t.get('exit_code', 'N/A')))}, "
            f"{esc(str(t.get('execution_time_ms', 0)))} ms) — "
            f"{esc(str(t.get('summary', '')))}</li>"
            for t in draft.tool_executions
        )
        lessons_li = "".join(f"<li>{esc(item)}</li>" for item in draft.lessons_learned)
        recs_li = "".join(f"<li>{esc(item)}</li>" for item in draft.recommendations)
        flag_html = (
            f"<code>{esc(draft.verified_flag)}</code>"
            if draft.verified_flag
            else "<em>Not verified / None</em>"
        )

        return (
            "<!DOCTYPE html>\n"
            "<html lang='en'>\n<head>\n<meta charset='utf-8'/>\n"
            f"<title>{esc(draft.title)}</title>\n"
            "<style>"
            "body{font-family:system-ui,-apple-system,sans-serif;max-width:900px;margin:2rem auto;"
            "padding:0 1.2rem;color:#0f172a;line-height:1.6;}"
            "h1,h2{color:#0f172a;border-bottom:1px solid #e2e8f0;padding-bottom:.3rem;}"
            "code{background:#f1f5f9;padding:.15rem .35rem;border-radius:4px;font-size:.92em;}"
            ".badge{display:inline-block;background:#e0f2fe;color:#0369a1;padding:.15rem .5rem;"
            "border-radius:999px;font-size:.85rem;font-weight:600;margin-right:.4rem;}"
            "</style>\n</head>\n<body>\n"
            f"<h1>{esc(draft.title)}</h1>\n"
            f"<p><span class='badge'>{esc(draft.category)}</span>"
            f"<span class='badge'>{esc(draft.difficulty)}</span></p>\n"
            f"<h2>Executive Summary</h2><p>{esc(draft.executive_summary)}</p>\n"
            f"<h2>Challenge Overview</h2>"
            f"<p>Challenge #{draft.challenge_id} — Category: {esc(draft.category)}, "
            f"Difficulty: {esc(draft.difficulty)}.</p>\n"
            f"<h2>Evidence Collected</h2><ul>{evidence_li or '<li>None</li>'}</ul>\n"
            f"<h2>Reasoning Summary</h2><p>{esc(draft.reasoning_summary)}</p>\n"
            f"<h2>Approved Tool Executions</h2><ul>{tools_li or '<li>None</li>'}</ul>\n"
            f"<h2>Results</h2><p>{esc(draft.results_summary)}</p>\n"
            f"<h2>Verified Flag</h2><p>{flag_html}</p>\n"
            f"<h2>Lessons Learned</h2><ul>{lessons_li or '<li>None</li>'}</ul>\n"
            f"<h2>Recommendations</h2><ul>{recs_li or '<li>None</li>'}</ul>\n"
            "</body>\n</html>"
        )

    def render_pdf_base64(self, draft: WriteupDraft) -> str:
        """
        Build a self-contained, spec-compliant PDF 1.4 document in pure Python
        and return its base64-encoded payload.
        """
        markdown_text = self.render_markdown(draft).replace("# ", "").replace("## ", "")
        wrapped = _wrap_lines(markdown_text, width=86)
        lines_per_page = 48
        pages = [
            wrapped[i : i + lines_per_page]
            for i in range(0, max(len(wrapped), 1), lines_per_page)
        ]

        # Object 1: Catalog, Object 2: Pages, Object 3: Font (Helvetica)
        # Then pairs of (Page object, Content stream object) per page.
        objects: list[bytes] = []
        page_obj_ids: list[int] = []
        next_obj_id = 4

        page_definitions: list[tuple[int, int, bytes]] = []
        for page_lines in pages:
            page_id = next_obj_id
            content_id = next_obj_id + 1
            next_obj_id += 2
            page_obj_ids.append(page_id)

            stream_cmds = ["BT", "/F1 10 Tf", "48 756 Td", "14 TL"]
            for line in page_lines:
                stream_cmds.append(f"({_pdf_escape(line)}) Tj T*")
            stream_cmds.append("ET")
            stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")
            page_definitions.append((page_id, content_id, stream_bytes))

        kids_ref = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
        objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
        objects.append(
            f"2 0 obj\n<< /Type /Pages /Kids [{kids_ref}] /Count {len(page_obj_ids)} >>\nendobj\n".encode(
                "ascii"
            )
        )
        objects.append(
            b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
        )

        for page_id, content_id, stream_bytes in page_definitions:
            page_obj = (
                f"{page_id} 0 obj\n"
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>\n"
                f"endobj\n"
            ).encode("ascii")
            content_obj = (
                f"{content_id} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
                + stream_bytes
                + b"\nendstream\nendobj\n"
            )
            objects.append(page_obj)
            objects.append(content_obj)

        header = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
        buf = bytearray(header)
        offsets: list[int] = [0]
        for obj in objects:
            offsets.append(len(buf))
            buf.extend(obj)

        xref_offset = len(buf)
        buf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
        buf.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

        buf.extend(
            (
                f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
                f"startxref\n{xref_offset}\n%%EOF\n"
            ).encode("ascii")
        )
        return base64.b64encode(bytes(buf)).decode("ascii")
