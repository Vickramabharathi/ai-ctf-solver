"""
============================================
Office Document Metadata Analysis Plugin
============================================
Parses Microsoft Office OpenXML documents (DOCX, XLSX, PPTX)
by inspecting internal ZIP XML streams (docProps/core.xml, docProps/app.xml).
Extracts document authors, creation timestamps, and revision histories.
============================================
"""

import time
import xml.etree.ElementTree as ET
import zipfile
from typing import Any

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput


class OfficeMetadataPlugin(BasePlugin):
    """Extracts metadata from Microsoft Office documents."""

    name = "office"
    version = "1.0.0"
    category = "forensics"
    description = "Extracts document properties, creator, revision, and timestamps from Office OpenXML documents"
    author = "CTF Solver Core"

    OFFICE_EXTENSIONS = {".docx", ".xlsx", ".pptx", ".docm", ".xlsm", ".pptm"}

    def supports_file(self, file_info: FileIntelligence) -> bool:
        return file_info.extension in self.OFFICE_EXTENSIONS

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
            if not zipfile.is_zipfile(file_path):
                return PluginOutput(
                    plugin=self.name,
                    status="skipped",
                    confidence=0.0,
                    execution_time=time.time() - start_time,
                    findings={"reason": "File is not a valid ZIP/OpenXML package"},
                )

            metadata: dict[str, str] = {}
            has_macros = False

            with zipfile.ZipFile(file_path, "r") as z:
                # Check for VBA Macros
                if any("vbaProject.bin" in name for name in z.namelist()):
                    has_macros = True

                # Parse docProps/core.xml
                if "docProps/core.xml" in z.namelist():
                    xml_data = z.read("docProps/core.xml")
                    root = ET.fromstring(xml_data)  # noqa: S314
                    for child in root:
                        tag_name = child.tag.split("}")[-1]  # Strip namespace
                        if child.text:
                            metadata[tag_name] = child.text.strip()

            findings = {
                "metadata": metadata,
                "has_macros": has_macros,
            }

            severity = "INFO"
            if has_macros:
                severity = "HIGH"
                recommendations.append(
                    "Document contains embedded VBA macros (vbaProject.bin)! "
                    "Inspect macro code for malicious payloads or obfuscated flags."
                )

            creator = metadata.get("creator") or metadata.get("lastModifiedBy")
            if creator:
                recommendations.append(
                    f"Document authored or modified by: '{creator}'. May provide OSINT or user credential hints."
                )

            evidence_items.append(
                EvidenceItem(
                    category="FORENSIC",
                    title=f"Office Metadata (Author: {creator or 'Unknown'})",
                    description=f"Office document '{file_info.filename}' analyzed (Has Macros: {has_macros}).",
                    raw_data=findings,
                    severity=severity,
                    weight=6.0 if has_macros else 2.0,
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
