"""
============================================
YARA Heuristic Signature Scanner Plugin
============================================
Applies high-signal heuristic security rules against file contents
to detect CTF artifacts, webshells, obfuscated base64 blobs, and shellcode.
============================================
"""

import re
import time
from typing import Any

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput


class YaraPlugin(BasePlugin):
    """Heuristic signature pattern matching for CTF artifacts and threat signatures."""

    name = "yara"
    version = "1.0.0"
    category = "general"
    description = "Applies heuristic signature rules to detect webshells, base64 blobs, and exploits"
    author = "CTF Solver Core"

    RULES = [
        {
            "name": "PHP_Webshell_Functions",
            "regex": re.compile(
                rb"(?:eval|passthru|shell_exec|system|popen)\s*\(\s*(?:\$_POST|\$_GET|\$_REQUEST|base64_decode)"
            ),
            "severity": "CRITICAL",
            "description": "Detected classic PHP webshell command execution pattern",
            "category": "WEB",
        },
        {
            "name": "Base64_Executable_Blob",
            "regex": re.compile(rb"(?:TVqQAAMAAAAEAAAA//8AALgA|TVoAAA)"),  # Base64 for MZ header
            "severity": "HIGH",
            "description": "Detected base64-encoded Windows PE executable header",
            "category": "BINARY",
        },
        {
            "name": "Shellcode_NOP_Sled",
            "regex": re.compile(rb"\x90{32,}"),  # 32 or more consecutive NOP instructions
            "severity": "HIGH",
            "description": "Detected NOP sled indicative of memory exploitation / shellcode buffer",
            "category": "BINARY",
        },
        {
            "name": "SQL_Injection_Test_Signature",
            "regex": re.compile(rb"(?:UNION\s+SELECT|'\s*OR\s*'1'='1|WAITFOR\s+DELAY)", re.IGNORECASE),
            "severity": "MEDIUM",
            "description": "Detected SQL injection payloads or test commands",
            "category": "WEB",
        },
    ]

    def supports_file(self, file_info: FileIntelligence) -> bool:
        return file_info.file_size <= 20 * 1024 * 1024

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

            matched_rules: list[dict[str, Any]] = []

            for rule in self.RULES:
                match = rule["regex"].search(data)
                if match:
                    matched_rules.append({
                        "rule": rule["name"],
                        "description": rule["description"],
                        "offset": match.start(),
                        "severity": rule["severity"],
                    })
                    evidence_items.append(
                        EvidenceItem(
                            category=rule["category"],
                            title=f"Signature Match: {rule['name']}",
                            description=rule["description"],
                            raw_data={"rule": rule["name"], "offset": match.start()},
                            severity=rule["severity"],
                            weight=9.0 if rule["severity"] == "CRITICAL" else 6.0,
                            confidence=95.0,
                        )
                    )
                    recommendations.append(f"Security Rule '{rule['name']}' triggered! {rule['description']}.")

            findings = {
                "matched_rules_count": len(matched_rules),
                "matched_rules": matched_rules,
            }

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
