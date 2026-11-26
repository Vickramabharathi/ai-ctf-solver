"""
============================================
File Entropy Analysis Plugin
============================================
Evaluates mathematical Shannon entropy and sliding window entropy
to detect packed executables, compressed payloads, and encrypted secrets.
============================================
"""

import time
from typing import Any

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput
from app.services.entropy_service import EntropyService


class FileEntropyPlugin(BasePlugin):
    """Calculates overall and chunked entropy to identify packing and encryption."""

    name = "entropy"
    version = "1.0.0"
    category = "entropy"
    description = "Evaluates Shannon entropy and chunked variations to flag packed or encrypted data"
    author = "CTF Solver Core"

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
                data = f.read(2 * 1024 * 1024)  # First 2MB for detailed analysis

            entropy = EntropyService.calculate_entropy(data)
            label = EntropyService.classify_entropy(entropy)
            windowed = EntropyService.calculate_windowed_entropy(data, window_size=1024, step_size=1024)

            # Count high-entropy chunks
            high_entropy_chunks = sum(1 for w in windowed if w["entropy"] >= 7.2)
            high_entropy_ratio = round(high_entropy_chunks / len(windowed), 2) if windowed else 0.0

            findings = {
                "overall_entropy": entropy,
                "entropy_label": label,
                "total_chunks_scanned": len(windowed),
                "high_entropy_chunks": high_entropy_chunks,
                "high_entropy_ratio": high_entropy_ratio,
            }

            severity = "INFO"
            confidence = 90.0

            if entropy >= 7.5:
                severity = "HIGH"
                recommendations.append(
                    "File displays extremely high entropy (>= 7.5). Very likely packed or encrypted. "
                    "Check for unpackers or cryptographic keys."
                )
            elif entropy >= 7.0:
                severity = "MEDIUM"
                recommendations.append(
                    "File displays moderate to high entropy (>= 7.0). "
                    "May contain compressed archives, media, or encoded blobs."
                )
            elif entropy < 1.0:
                recommendations.append(
                    "File has extremely low entropy (< 1.0). "
                    "Consists primarily of zeroes, repetitive bytes, or uniform padding."
                )

            desc = f"File '{file_info.filename}' measured Shannon entropy {entropy:.4f} (Label: {label})."
            evidence_items.append(
                EvidenceItem(
                    category="ENTROPY",
                    title=f"Entropy Analysis: {entropy:.2f} ({label})",
                    description=desc,
                    raw_data=findings,
                    severity=severity,
                    weight=7.0 if severity == "HIGH" else 2.0,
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

        except Exception as e:
            return PluginOutput(
                plugin=self.name,
                status="failed",
                confidence=0.0,
                execution_time=time.time() - start_time,
                error_message=str(e),
            )
