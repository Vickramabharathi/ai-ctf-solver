"""
============================================
ELF Binary Static Analysis Plugin
============================================
Parses Linux Executable and Linkable Format (ELF) binaries using pyelftools.
Extracts architecture, endianness, entry point, sections, dynamic symbols,
and checks binary security mitigations (NX, PIE, Canary, RELRO).
============================================
"""

import time
from typing import Any

from elftools.elf.dynamic import DynamicSection
from elftools.elf.elffile import ELFFile
from elftools.elf.sections import SymbolTableSection

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput


class ELFPlugin(BasePlugin):
    """Deep inspection of ELF binaries and security mitigations."""

    name = "elf"
    version = "1.0.0"
    category = "binary"
    description = "Parses ELF header, architecture, sections, symbols, and evaluates NX, PIE, and RELRO"
    author = "CTF Solver Core"

    def supports_file(self, file_info: FileIntelligence) -> bool:
        return (
            file_info.mime_type == "application/x-executable"
            or file_info.magic_bytes.startswith("7f454c46")
            or file_info.extension in {".elf", ".so", ".bin", ".o", ".out"}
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
                elf = ELFFile(f)

                # 1. Header Information
                header = elf.header
                arch = header.e_machine
                bitness = 64 if elf.elfclass == 64 else 32
                endianness = "little" if elf.little_endian else "big"
                entry_point = hex(header.e_entry)
                elf_type = header.e_type  # ET_EXEC, ET_DYN, etc.

                # 2. Section Headers
                sections: list[str] = []
                for s in elf.iter_sections():
                    sections.append(s.name)

                # 3. Dynamic Libraries (DT_NEEDED)
                needed_libs: list[str] = []
                for s in elf.iter_sections():
                    if isinstance(s, DynamicSection):
                        for tag in s.iter_tags():
                            if tag.entry.d_tag == "DT_NEEDED":
                                needed_libs.append(tag.needed)

                # 4. Symbol Extraction
                symbols: list[str] = []
                has_canary = False
                for s in elf.iter_sections():
                    if isinstance(s, SymbolTableSection):
                        for sym in s.iter_symbols():
                            if sym.name:
                                symbols.append(sym.name)
                                if "__stack_chk_fail" in sym.name:
                                    has_canary = True

                # 5. Security Mitigations
                # NX / Stack Executability
                nx_enabled = True
                for seg in elf.iter_segments():
                    if seg.header.p_type == "PT_GNU_STACK":
                        # If p_flags & 1 (PF_X) is set, stack is executable!
                        if seg.header.p_flags & 1:
                            nx_enabled = False
                        break

                # PIE / Position Independent Executable
                pie_enabled = elf_type == "ET_DYN"

                # RELRO
                relro = "NO_RELRO"
                has_gnu_relro = any(seg.header.p_type == "PT_GNU_RELRO" for seg in elf.iter_segments())
                if has_gnu_relro:
                    relro = "PARTIAL"
                    # Full RELRO if BIND_NOW dynamic flag exists
                    for s in elf.iter_sections():
                        if isinstance(s, DynamicSection):
                            for tag in s.iter_tags():
                                if tag.entry.d_tag in ("DT_BIND_NOW", "DT_FLAGS") and getattr(tag, "bind_now", False):
                                    relro = "FULL"

                security_mitigations = {
                    "nx_enabled": nx_enabled,
                    "pie_enabled": pie_enabled,
                    "stack_canary": has_canary,
                    "relro": relro,
                }

                notable_kws = ("flag", "main", "vuln", "auth", "win", "backdoor", "system")
                notable = [s for s in symbols if any(kw in s.lower() for kw in notable_kws)][:20]

                findings = {
                    "architecture": arch,
                    "bitness": bitness,
                    "endianness": endianness,
                    "entry_point": entry_point,
                    "elf_type": elf_type,
                    "sections_count": len(sections),
                    "sections": sections[:25],
                    "needed_libraries": needed_libs,
                    "symbols_count": len(symbols),
                    "notable_symbols": notable,
                    "security_mitigations": security_mitigations,
                }

                # Generate recommendations based on mitigations
                if not nx_enabled:
                    recommendations.append(
                        "NX (No-Execute) is DISABLED. Shellcode on the stack/heap is directly executable!"
                    )
                if not has_canary:
                    recommendations.append(
                        "Stack Canary protection is MISSING. Vulnerable to stack buffer overflow exploitation."
                    )
                if not pie_enabled:
                    recommendations.append(
                        "PIE is DISABLED. Binary addresses are fixed in memory, simplifying ROP exploitation."
                    )

                desc = (
                    f"ELF binary '{file_info.filename}' (Entry: {entry_point}, "
                    f"NX: {nx_enabled}, PIE: {pie_enabled}, Canary: {has_canary})."
                )
                evidence_items.append(
                    EvidenceItem(
                        category="BINARY",
                        title=f"ELF Binary Architecture: {arch} ({bitness}-bit)",
                        description=desc,
                        raw_data=findings,
                        severity="HIGH" if (not nx_enabled or not has_canary) else "INFO",
                        weight=8.0,
                        confidence=100.0,
                    )
                )

                return PluginOutput(
                    plugin=self.name,
                    status="success",
                    confidence=100.0,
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
