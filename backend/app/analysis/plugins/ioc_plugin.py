"""
============================================
IOC & Pattern Matching Plugin
============================================
Extracts Indicators of Compromise: CTF Flags, IPs, URLs, Domains,
Emails, Hashes, Wallets, Mutexes, Registry Keys, Passwords, and API Keys.
============================================
"""

import time
from typing import Any

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput
from app.services.evidence_service import EvidenceService
from app.services.ioc_service import IOCService


class IOCPlugin(BasePlugin):
    """Scans file strings and byte streams for Indicators of Compromise and CTF flags."""

    name = "ioc"
    version = "1.0.0"
    category = "ioc"
    description = "Extracts CTF flags (flag{}, HTB{}, THM{}), network indicators, wallets, and credentials"
    author = "CTF Solver Core"

    def supports_file(self, file_info: FileIntelligence) -> bool:
        return file_info.file_size <= 50 * 1024 * 1024

    async def analyze(
        self,
        file_path: str,
        file_info: FileIntelligence,
        context: dict[str, Any] | None = None,
    ) -> PluginOutput:
        start_time = time.time()
        recommendations: list[str] = []
        evidence_items: list[EvidenceItem] = []

        try:
            with open(file_path, "rb") as f:
                raw_bytes = f.read(5 * 1024 * 1024)

            # Decode text representation for regex search
            text = raw_bytes.decode("latin-1", errors="ignore")
            indicators = IOCService.extract_from_text(text)

            # Group indicators by type
            grouped: dict[str, list[str]] = {}
            flags_found: list[str] = []

            for ind in indicators:
                grouped.setdefault(ind.indicator_type, []).append(ind.value)
                if ind.indicator_type == "FLAG":
                    flags_found.append(ind.value)
                    evidence_items.append(EvidenceService.create_flag_evidence(ind))

            if flags_found:
                recommendations.append(
                    f"Direct CTF Flag(s) Discovered: {', '.join(flags_found)}. Verify flag validity immediately!"
                )

            # Add other IOC evidence
            for ind_type, values in grouped.items():
                if ind_type != "FLAG" and values:
                    desc = f"Identified {len(values)} distinct {ind_type} values in '{file_info.filename}'."
                    evidence_items.append(
                        EvidenceItem(
                            category="NETWORK" if ind_type in {"IP", "URL", "DOMAIN"} else "CRYPTO",
                            title=f"Extracted {ind_type} Indicators ({len(values)})",
                            description=desc,
                            raw_data={"type": ind_type, "values": values[:20]},
                            severity="HIGH" if ind_type in {"SSH_KEY", "API_KEY"} else "INFO",
                            weight=6.0 if ind_type in {"SSH_KEY", "API_KEY"} else 2.0,
                            confidence=90.0,
                        )
                    )

            findings: dict[str, Any] = {
                "total_indicators": len(indicators),
                "flags_count": len(flags_found),
                "flags": flags_found,
                "indicators_by_type": {k: len(v) for k, v in grouped.items()},
                "samples": {k: v[:5] for k, v in grouped.items()},
            }

            return PluginOutput(
                plugin=self.name,
                status="success",
                confidence=100.0 if flags_found else 90.0,
                execution_time=time.time() - start_time,
                findings=findings,
                recommendations=recommendations,
                evidence_items=evidence_items,
                indicators=indicators,
            )

        except Exception as e:
            return PluginOutput(
                plugin=self.name,
                status="failed",
                confidence=0.0,
                execution_time=time.time() - start_time,
                error_message=str(e),
            )
