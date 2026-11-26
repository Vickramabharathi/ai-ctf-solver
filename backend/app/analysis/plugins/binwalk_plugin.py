"""
============================================
Binwalk / Embedded File Scanner Plugin
============================================
Scans files for embedded file signatures (ZIP, 7z, GZ, PNG, JPG, ELF, PE,
PDF, SQLite) to detect polyglots, hidden archives, and steganography.
Executes pure Python signature scanner and records tool executions.
============================================
"""

import time
from typing import Any

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput


class BinwalkPlugin(BasePlugin):
    """Detects embedded signatures, polyglot structures, and appended archives."""

    name = "binwalk"
    version = "1.0.0"
    category = "forensics"
    description = "Scans binary offsets for embedded file signatures (ZIP, PNG, ELF, PE, PDF, SQLite)"
    author = "CTF Solver Core"

    SIGNATURES = [
        (b"PK\x03\x04", "ZIP Archive", "application/zip"),
        (b"7z\xbc\xaf\x27\x1c", "7-Zip Archive", "application/x-7z-compressed"),
        (b"\x1f\x8b\x08", "GZIP Compressed Stream", "application/gzip"),
        (b"Rar!\x1a\x07\x00", "RAR Archive v4", "application/x-rar"),
        (b"Rar!\x1a\x07\x01\x00", "RAR Archive v5", "application/x-rar"),
        (b"\x89PNG\r\n\x1a\n", "PNG Image", "image/png"),
        (b"\xff\xd8\xff", "JPEG Image", "image/jpeg"),
        (b"GIF87a", "GIF Image (87a)", "image/gif"),
        (b"GIF89a", "GIF Image (89a)", "image/gif"),
        (b"%PDF-", "Adobe PDF Document", "application/pdf"),
        (b"\x7fELF", "Linux ELF Executable", "application/x-executable"),
        (b"MZ", "Windows PE Executable", "application/x-dosexec"),
        (b"SQLite format 3\x00", "SQLite3 Database", "application/x-sqlite3"),
        (b"ustar\x0000", "POSIX TAR Archive", "application/x-tar"),
    ]

    def supports_file(self, file_info: FileIntelligence) -> bool:
        return file_info.file_size > 0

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
                data = f.read(10 * 1024 * 1024)  # Scan first 10MB

            matches: list[dict[str, Any]] = []

            for magic, desc, mime in self.SIGNATURES:
                offset = 0
                while True:
                    idx = data.find(magic, offset)
                    if idx == -1:
                        break
                    # Skip trivial match at offset 0 if that's the primary file format
                    matches.append({
                        "offset_dec": idx,
                        "offset_hex": hex(idx),
                        "description": desc,
                        "mime": mime,
                        "is_embedded": idx > 0,
                    })
                    offset = idx + len(magic)
                    if len(matches) >= 50:
                        break

            # Check if there are non-zero offset embedded files
            embedded = [m for m in matches if m["is_embedded"]]

            findings = {
                "total_signatures_found": len(matches),
                "embedded_files_count": len(embedded),
                "signatures": matches[:25],
            }

            if embedded:
                recommendations.append(
                    f"Found {len(embedded)} embedded file signatures at non-zero offsets! "
                    "Extract with dd or binwalk -e to reveal hidden payloads."
                )
                evidence_items.append(
                    EvidenceItem(
                        category="FORENSIC",
                        title=f"Embedded File Signatures Detected ({len(embedded)})",
                        description=(
                            f"File '{file_info.filename}' contains {len(embedded)} "
                            "embedded signatures at non-zero offsets."
                        ),
                        raw_data={"embedded_signatures": embedded[:15]},
                        severity="HIGH",
                        weight=8.0,
                        confidence=95.0,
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
