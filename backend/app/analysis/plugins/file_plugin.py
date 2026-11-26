"""
============================================
File Classification Plugin
============================================
Analyzes magic bytes, MIME types, headers, architecture hints,
and binary vs. text characteristics.
============================================
"""

import time
from typing import Any

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput


class FilePlugin(BasePlugin):
    """Core file identification and format analysis plugin."""

    name = "file"
    version = "1.0.0"
    category = "metadata"
    description = "Inspects file magic bytes, MIME type, format signatures, and execution characteristics"
    author = "CTF Solver Core"

    def supports_file(self, file_info: FileIntelligence) -> bool:
        # File plugin supports all files
        return True

    async def analyze(
        self,
        file_path: str,
        file_info: FileIntelligence,
        context: dict[str, Any] | None = None,
    ) -> PluginOutput:
        start_time = time.time()
        findings: dict[str, Any] = {
            "filename": file_info.filename,
            "mime_type": file_info.mime_type,
            "magic_bytes": file_info.magic_bytes,
            "file_size": file_info.file_size,
            "is_text": file_info.is_text,
            "is_binary": file_info.is_binary,
            "is_archive": file_info.is_archive,
            "encoding": file_info.encoding,
        }
        recommendations: list[str] = []
        evidence_items: list[EvidenceItem] = []

        # Classification heuristics
        file_desc = "Unknown binary/data format"
        confidence = 90.0

        if file_info.is_archive:
            file_desc = f"Archive Container ({file_info.extension})"
            recommendations.append(
                "Inspect extracted contents for sub-challenges, hidden steganography, or scripts."
            )
            confidence = 100.0
        elif file_info.mime_type == "application/x-executable" or file_info.magic_bytes.startswith("7f454c46"):
            file_desc = "Linux Executable and Linkable Format (ELF)"
            recommendations.append(
                "Run reverse engineering tools (readelf, objdump, Ghidra). Check mitigations (NX, PIE, Canary)."
            )
            confidence = 100.0
        elif file_info.mime_type == "application/x-dosexec" or file_info.magic_bytes.startswith("4d5a"):
            file_desc = "Windows Portable Executable (PE / EXE / DLL)"
            recommendations.append(
                "Inspect PE headers, imported APIs (pefile), and section entropy for packing."
            )
            confidence = 100.0
        elif file_info.mime_type == "application/pdf":
            file_desc = "Adobe Portable Document Format (PDF)"
            recommendations.append(
                "Check for embedded streams, hidden attachments, and /JavaScript actions."
            )
            confidence = 100.0
        elif file_info.mime_type in {"application/vnd.tcpdump.pcap", "application/x-pcapng"}:
            file_desc = "Packet Capture (PCAP/PCAPNG)"
            recommendations.append(
                "Analyze network conversations, extracted HTTP objects, DNS queries, and credentials."
            )
            confidence = 100.0
        elif file_info.mime_type.startswith("image/"):
            file_desc = f"Image File ({file_info.mime_type})"
            recommendations.append(
                "Check image EXIF metadata, trailing appended bytes, and LSB steganography."
            )
            confidence = 95.0
        elif file_info.is_text:
            file_desc = f"Plain Text Document / Source Code ({file_info.encoding})"
            recommendations.append(
                "Scan text for configuration secrets, source code vulnerabilities, or embedded flags."
            )
            confidence = 95.0

        findings["format_description"] = file_desc

        evidence_items.append(
            EvidenceItem(
                category="METADATA",
                title=f"File Identification: {file_desc}",
                description=f"File '{file_info.filename}' identified as {file_desc} with MIME '{file_info.mime_type}'.",
                raw_data=findings,
                severity="INFO",
                weight=1.0,
                confidence=confidence,
            )
        )

        return PluginOutput(
            plugin=self.name,
            status="success",
            confidence=confidence,
            execution_time=time.time() - start_time,
            findings=findings,
            recommendations=recommendations,
            evidence_items=evidence_items,
        )
