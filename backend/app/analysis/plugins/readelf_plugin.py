"""
============================================
Readelf Section Disassembly & Header Plugin
============================================
Inspects ELF file section layout, relocations, and headers.
Supports external readelf CLI tool with pure-Python pyelftools fallback.
============================================
"""

import shutil
import subprocess
import time
from typing import Any

from elftools.elf.elffile import ELFFile

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput, ToolExecutionRecord


class ReadelfPlugin(BasePlugin):
    """Disassembles and formats ELF section headers and program segments."""

    name = "readelf"
    version = "1.0.0"
    category = "binary"
    description = "Extracts ELF headers, segments, and section layout with tool execution recording"
    author = "CTF Solver Core"

    def supports_file(self, file_info: FileIntelligence) -> bool:
        return (
            file_info.mime_type == "application/x-executable"
            or file_info.magic_bytes.startswith("7f454c46")
            or file_info.extension in {".elf", ".so", ".bin", ".o"}
        )

    async def analyze(
        self,
        file_path: str,
        file_info: FileIntelligence,
        context: dict[str, Any] | None = None,
    ) -> PluginOutput:
        start_time = time.time()
        findings: dict[str, Any] = {}
        tool_executions: list[ToolExecutionRecord] = []
        evidence_items: list[EvidenceItem] = []

        try:
            # Check if system readelf CLI is available
            readelf_bin = shutil.which("readelf")
            if readelf_bin:
                t0 = time.time()
                proc = subprocess.run(  # noqa: S603
                    [readelf_bin, "-h", "-S", file_path],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                t_exec = time.time() - t0
                tool_executions.append(
                    ToolExecutionRecord(
                        tool_name="readelf",
                        command=f"readelf -h -S {file_path}",
                        exit_code=proc.returncode,
                        stdout=proc.stdout[:2000] if proc.stdout else None,
                        stderr=proc.stderr[:500] if proc.stderr else None,
                        execution_time=round(t_exec, 3),
                    )
                )
                findings["tool_used"] = "system_readelf"
                findings["stdout_preview"] = proc.stdout[:1000] if proc.stdout else ""
            else:
                # Pure Python fallback using pyelftools
                with open(file_path, "rb") as f:
                    elf = ELFFile(f)
                    sections = [
                        {"name": s.name, "size": s.data_size, "addr": hex(s["sh_addr"])}
                        for s in elf.iter_sections()
                    ]
                findings["tool_used"] = "pyelftools_fallback"
                findings["sections"] = sections[:30]

            evidence_items.append(
                EvidenceItem(
                    category="BINARY",
                    title="Readelf Section Layout",
                    description=f"Extracted ELF headers and section mappings for '{file_info.filename}'.",
                    raw_data=findings,
                    severity="INFO",
                    weight=3.0,
                    confidence=100.0,
                )
            )

            return PluginOutput(
                plugin=self.name,
                status="success",
                confidence=100.0,
                execution_time=time.time() - start_time,
                findings=findings,
                evidence_items=evidence_items,
                tool_executions=tool_executions,
            )

        except Exception as e:
            return PluginOutput(
                plugin=self.name,
                status="failed",
                confidence=0.0,
                execution_time=time.time() - start_time,
                error_message=str(e),
            )
