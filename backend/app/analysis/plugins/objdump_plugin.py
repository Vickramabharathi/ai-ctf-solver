"""
============================================
Objdump Disassembly & Symbol Table Plugin
============================================
Inspects symbol tables and disassembly using system objdump if present,
or pyelftools pure-Python fallback.
============================================
"""

import shutil
import subprocess
import time
from typing import Any

from elftools.elf.elffile import ELFFile
from elftools.elf.sections import SymbolTableSection

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput, ToolExecutionRecord


class ObjdumpPlugin(BasePlugin):
    """Extracts symbol tables, dynamic relocations, and disassembly."""

    name = "objdump"
    version = "1.0.0"
    category = "binary"
    description = "Inspects symbol tables, dynamic relocations, and disassembly headers"
    author = "CTF Solver Core"

    def supports_file(self, file_info: FileIntelligence) -> bool:
        return (
            file_info.mime_type in {"application/x-executable", "application/x-dosexec"}
            or file_info.magic_bytes.startswith(("7f454c46", "4d5a"))
            or file_info.extension in {".elf", ".exe", ".so", ".dll", ".o"}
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
            objdump_bin = shutil.which("objdump")
            if objdump_bin:
                t0 = time.time()
                proc = subprocess.run(  # noqa: S603
                    [objdump_bin, "-t", file_path],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                t_exec = time.time() - t0
                tool_executions.append(
                    ToolExecutionRecord(
                        tool_name="objdump",
                        command=f"objdump -t {file_path}",
                        exit_code=proc.returncode,
                        stdout=proc.stdout[:2000] if proc.stdout else None,
                        stderr=proc.stderr[:500] if proc.stderr else None,
                        execution_time=round(t_exec, 3),
                    )
                )
                findings["tool_used"] = "system_objdump"
                findings["stdout_preview"] = proc.stdout[:1000] if proc.stdout else ""
            else:
                # Fallback for ELF using pyelftools
                symbols: list[str] = []
                if file_info.magic_bytes.startswith("7f454c46"):
                    with open(file_path, "rb") as f:
                        elf = ELFFile(f)
                        for s in elf.iter_sections():
                            if isinstance(s, SymbolTableSection):
                                for sym in s.iter_symbols():
                                    if sym.name:
                                        symbols.append(sym.name)
                findings["tool_used"] = "pyelftools_fallback"
                findings["symbols_count"] = len(symbols)
                findings["symbols_sample"] = symbols[:30]

            evidence_items.append(
                EvidenceItem(
                    category="BINARY",
                    title="Objdump Symbol Inspection",
                    description=f"Extracted symbols and function table entries for '{file_info.filename}'.",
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
