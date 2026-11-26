"""
============================================
Strings Analysis Plugin
============================================
Extracts ASCII and UTF-16 printable strings from binary and data files.
Detects interesting keywords, embedded file paths, commands, and secrets.
============================================
"""

import re
import time
from typing import Any

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput


class StringsPlugin(BasePlugin):
    """Extracts and analyzes printable strings from target files."""

    name = "strings"
    version = "1.0.0"
    category = "forensics"
    description = "Extracts ASCII and UTF-16LE printable strings, scoring interesting keywords and commands"
    author = "CTF Solver Core"

    ASCII_REGEX = re.compile(rb"[\x20-\x7e]{4,}")
    UTF16_REGEX = re.compile(rb"(?:[\x20-\x7e]\x00){4,}")

    INTERESTING_KEYWORDS = [
        "flag", "password", "passwd", "secret", "token", "admin", "root",
        "key", "http://", "https://", "SELECT", "INSERT", "system(",
        "/bin/sh", "/bin/bash", "cmd.exe", "powershell", "eval(", "exec(",
        "BEGIN RSA PRIVATE KEY", "AKIA"
    ]

    def supports_file(self, file_info: FileIntelligence) -> bool:
        # Strings can be extracted from any file under 50MB
        return file_info.file_size <= 50 * 1024 * 1024

    async def analyze(
        self,
        file_path: str,
        file_info: FileIntelligence,
        context: dict[str, Any] | None = None,
    ) -> PluginOutput:
        start_time = time.time()
        findings: dict[str, Any] = {}
        recommendations: list[str] = []
        evidence_items: list[EvidenceItem] = []

        try:
            with open(file_path, "rb") as f:
                data = f.read(5 * 1024 * 1024)  # Read up to 5MB for strings analysis

            # 1. Extract ASCII strings
            ascii_strings: list[str] = [
                m.group(0).decode("ascii", errors="ignore")
                for m in self.ASCII_REGEX.finditer(data)
            ]

            # 2. Extract UTF-16LE strings
            utf16_strings: list[str] = [
                m.group(0).decode("utf-16le", errors="ignore")
                for m in self.UTF16_REGEX.finditer(data)
            ]

            all_strings = ascii_strings + utf16_strings
            total_strings = len(all_strings)

            # 3. Filter interesting strings
            interesting: list[str] = []
            for s in all_strings:
                s_lower = s.lower()
                if any(kw in s_lower for kw in self.INTERESTING_KEYWORDS):
                    interesting.append(s[:200])
                    if len(interesting) >= 50:
                        break

            findings = {
                "total_strings_count": total_strings,
                "ascii_count": len(ascii_strings),
                "utf16_count": len(utf16_strings),
                "interesting_strings_count": len(interesting),
                "interesting_strings": interesting[:30],
                "sample_strings": all_strings[:20],
            }

            if interesting:
                recommendations.append(
                    f"Found {len(interesting)} suspicious or high-interest strings."
                )
                desc = (
                    f"Identified {len(interesting)} strings matching security keywords in '{file_info.filename}'."
                )
                evidence_items.append(
                    EvidenceItem(
                        category="FORENSIC",
                        title=f"Interesting Strings Found ({len(interesting)})",
                        description=desc,
                        raw_data={"interesting_strings": interesting[:30]},
                        severity="MEDIUM" if len(interesting) > 5 else "LOW",
                        weight=5.0,
                        confidence=90.0,
                    )
                )

            return PluginOutput(
                plugin=self.name,
                status="success",
                confidence=95.0,
                execution_time=time.time() - start_time,
                findings=findings,
                recommendations=recommendations,
                evidence_items=evidence_items,
            )

        except Exception as e:
            return PluginOutput(
                plugin=self.name,
                status="failed",
                confidence=0.0,
                execution_time=time.time() - start_time,
                error_message=str(e),
            )
