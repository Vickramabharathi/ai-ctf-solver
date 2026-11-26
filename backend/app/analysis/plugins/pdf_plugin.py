"""
============================================
PDF Document Static Analysis Plugin
============================================
Parses Adobe PDF files, inspects document structure, metadata,
page count, encryption, and detects dangerous object streams
(/JavaScript, /JS, /Launch, /EmbeddedFiles, /OpenAction).
============================================
"""

import re
import time
from typing import Any

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput


class PDFPlugin(BasePlugin):
    """Static analysis of Adobe PDF documents and embedded action scripts."""

    name = "pdf"
    version = "1.0.0"
    category = "forensics"
    description = "Inspects PDF metadata, object structure, encryption, and suspicious /JavaScript or /Launch streams"
    author = "CTF Solver Core"

    DANGEROUS_PDF_KEYWORDS = [
        "/JavaScript", "/JS", "/Launch", "/EmbeddedFiles",
        "/OpenAction", "/AA", "/AcroForm", "/XFA", "/SubmitForm"
    ]

    def supports_file(self, file_info: FileIntelligence) -> bool:
        return (
            file_info.mime_type == "application/pdf"
            or file_info.magic_bytes.startswith("25504446")
            or file_info.extension == ".pdf"
        )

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
                data = f.read(10 * 1024 * 1024)

            text = data.decode("latin-1", errors="ignore")

            # 1. Version header
            version_match = re.search(r"%PDF-(\d+\.\d+)", text)
            pdf_version = version_match.group(1) if version_match else "Unknown"

            # 2. Object and Stream counts
            obj_count = len(re.findall(r"\d+\s+\d+\s+obj", text))
            stream_count = len(re.findall(r"\bstream\b", text))
            is_encrypted = "/Encrypt" in text

            # 3. Check for dangerous actions & triggers
            detected_keywords: dict[str, int] = {}
            for kw in self.DANGEROUS_PDF_KEYWORDS:
                count = len(re.findall(re.escape(kw), text))
                if count > 0:
                    detected_keywords[kw] = count

            findings = {
                "pdf_version": pdf_version,
                "objects_count": obj_count,
                "streams_count": stream_count,
                "is_encrypted": is_encrypted,
                "dangerous_keywords_detected": detected_keywords,
            }

            severity = "INFO"
            if "/JavaScript" in detected_keywords or "/Launch" in detected_keywords:
                severity = "HIGH"
                recommendations.append(
                    "Detected /JavaScript or /Launch actions in PDF! "
                    "May contain embedded exploit or automated malicious payloads."
                )
            elif detected_keywords:
                severity = "MEDIUM"
                recommendations.append(
                    "Detected active forms or embedded streams in PDF. "
                    "Inspect inner streams for hidden flags or data."
                )

            desc = (
                f"PDF file '{file_info.filename}' analyzed "
                f"(Encrypted: {is_encrypted}, Active Keywords: {list(detected_keywords.keys())})."
            )
            evidence_items.append(
                EvidenceItem(
                    category="FORENSIC",
                    title=f"PDF Analysis (v{pdf_version}, Objects: {obj_count})",
                    description=desc,
                    raw_data=findings,
                    severity=severity,
                    weight=7.0 if severity == "HIGH" else 2.0,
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
