"""
============================================
HashID Cryptographic Identifier Plugin
============================================
Inspects cryptographic hash strings and candidates extracted from files,
identifying hashing algorithms, hashcat modes, and John the Ripper formats.
============================================
"""

import time
from typing import Any

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput
from app.services.hash_service import HashService


class HashIDPlugin(BasePlugin):
    """Analyzes and identifies hash algorithms and cracking modes."""

    name = "hashid"
    version = "1.0.0"
    category = "crypto"
    description = "Identifies cryptographic hash formats with Hashcat and John the Ripper mode parameters"
    author = "CTF Solver Core"

    def supports_file(self, file_info: FileIntelligence) -> bool:
        # Check files that might contain hashes (text, configs, dumps, etc.)
        return file_info.is_text or file_info.file_size <= 5 * 1024 * 1024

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
                data = f.read(500 * 1024)

            text = data.decode("latin-1", errors="ignore")
            lines = [line.strip() for line in text.splitlines() if line.strip()]

            identified_hashes: list[dict[str, Any]] = []

            for line in lines[:200]:
                candidates = HashService.identify_hash(line)
                if candidates:
                    identified_hashes.append({
                        "hash_string": line[:64],
                        "candidates": candidates,
                    })

            findings = {
                "identified_hashes_count": len(identified_hashes),
                "identified_hashes": identified_hashes[:20],
            }

            if identified_hashes:
                best_mode = identified_hashes[0]["candidates"][0]
                recommendations.append(
                    f"Identified candidate hash '{best_mode['name']}'. Crack with: "
                    f"hashcat -m {best_mode['hashcat']} or john --format={best_mode['john']}"
                )
                desc = f"Identified {len(identified_hashes)} candidate hash strings in '{file_info.filename}'."
                evidence_items.append(
                    EvidenceItem(
                        category="CRYPTO",
                        title=f"Cryptographic Hash Identified: {best_mode['name']}",
                        description=desc,
                        raw_data={"samples": identified_hashes[:10]},
                        severity="MEDIUM",
                        weight=5.0,
                        confidence=best_mode.get("confidence", 90.0),
                    )
                )

            return PluginOutput(
                plugin=self.name,
                status="success",
                confidence=90.0,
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
