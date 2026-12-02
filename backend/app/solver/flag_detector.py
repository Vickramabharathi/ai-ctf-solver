"""
============================================
Flag Pattern Detection Engine (Phase 10)
============================================
Scans ONLY verifiable outputs (Phase 6 tool outputs, extracted file
evidence, challenge validator responses, or confirmed user inputs) for
known and custom CTF flag formats.
============================================
"""

from __future__ import annotations

import re
from dataclasses import dataclass

DEFAULT_FLAG_PATTERNS: tuple[tuple[str, str], ...] = (
    ("HTB", r"\bHTB\{[^\}\r\n]{2,200}\}"),
    ("picoCTF", r"\bpicoCTF\{[^\}\r\n]{2,200}\}"),
    ("THM", r"\bTHM\{[^\}\r\n]{2,200}\}"),
    ("flag", r"(?i)\bflag\{[^\}\r\n]{2,200}\}"),
    ("CTF", r"\bCTF\{[^\}\r\n]{2,200}\}"),
)


@dataclass(frozen=True)
class FlagMatch:
    """Represents a candidate flag matched from verifiable output."""

    flag: str
    pattern_name: str
    source: str
    confidence: float


class FlagDetector:
    """
    Configurable regex-based flag detector supporting standard CTF
    prefixes as well as user-supplied custom flag patterns.
    """

    def __init__(self, custom_patterns: list[str] | None = None) -> None:
        self._compiled: list[tuple[str, re.Pattern[str]]] = []
        for idx, raw_pattern in enumerate(custom_patterns or [], start=1):
            cleaned = (raw_pattern or "").strip()
            if not cleaned:
                continue
            try:
                self._compiled.append((f"custom_{idx}", re.compile(cleaned)))
            except re.error:
                # Ignore malformed regexes gracefully rather than crashing the solver.
                continue

        for name, pattern in DEFAULT_FLAG_PATTERNS:
            self._compiled.append((name, re.compile(pattern)))

    @property
    def active_pattern_names(self) -> list[str]:
        return [name for name, _ in self._compiled]

    def scan_text(self, text: str, source: str = "tool_output") -> list[FlagMatch]:
        """Scan a single text snippet and return ordered FlagMatch candidates."""
        if not text:
            return []

        matches: list[FlagMatch] = []
        seen: set[str] = set()
        for pattern_name, compiled in self._compiled:
            for m in compiled.finditer(text):
                candidate = m.group(0).strip()
                if not candidate or candidate in seen:
                    continue
                seen.add(candidate)
                # Custom patterns or canonical prefixes carry high format confidence.
                confidence = 0.96 if pattern_name.startswith("custom_") else 0.90
                matches.append(
                    FlagMatch(
                        flag=candidate,
                        pattern_name=pattern_name,
                        source=source,
                        confidence=confidence,
                    )
                )
        return matches

    def scan_sources(self, sources: dict[str, str]) -> list[FlagMatch]:
        """Scan a mapping of `{source_label: text}` and deduplicate results."""
        all_matches: list[FlagMatch] = []
        best_by_flag: dict[str, FlagMatch] = {}
        for source_label, content in sources.items():
            for match in self.scan_text(content, source=source_label):
                existing = best_by_flag.get(match.flag)
                if existing is None or match.confidence > existing.confidence:
                    best_by_flag[match.flag] = match

        all_matches.extend(best_by_flag.values())
        all_matches.sort(key=lambda item: item.confidence, reverse=True)
        return all_matches

    def matches_expected_format(self, candidate: str) -> tuple[bool, str | None]:
        """Check whether a candidate flag satisfies at least one configured pattern."""
        if not candidate:
            return False, None
        cleaned = candidate.strip()
        for pattern_name, compiled in self._compiled:
            if compiled.fullmatch(cleaned):
                return True, pattern_name
        return False, None
