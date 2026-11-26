"""
============================================
PE Windows Executable Static Analysis Plugin
============================================
Parses Windows Portable Executable (PE32 / PE32+) binaries using pefile.
Extracts compile timestamps, headers, sections, section entropy,
imported DLLs and APIs, exports, and security mitigations (ASLR, DEP, SEH).
============================================
"""

import time
from typing import Any

import pefile

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput


class PEPlugin(BasePlugin):
    """Deep inspection of Windows PE binaries (EXE, DLL, SYS)."""

    name = "pe"
    version = "1.0.0"
    category = "binary"
    description = "Parses Windows PE headers, imports, exports, section entropy, and ASLR/DEP flags"
    author = "CTF Solver Core"

    def supports_file(self, file_info: FileIntelligence) -> bool:
        return (
            file_info.mime_type == "application/x-dosexec"
            or file_info.magic_bytes.startswith("4d5a")
            or file_info.extension in {".exe", ".dll", ".sys", ".drv", ".ocx"}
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
            pe = pefile.PE(file_path)

            # 1. Header Information
            machine = hex(pe.FILE_HEADER.Machine)
            is_64bit = pe.FILE_HEADER.Machine == pefile.MACHINE_TYPE["IMAGE_FILE_MACHINE_AMD64"]
            entry_point = hex(pe.OPTIONAL_HEADER.AddressOfEntryPoint)
            image_base = hex(pe.OPTIONAL_HEADER.ImageBase)
            compile_timestamp = pe.FILE_HEADER.TimeDateStamp

            # 2. Section Analysis & Section Entropy
            sections: list[dict[str, Any]] = []
            has_packed_sections = False
            for sec in pe.sections:
                sec_name = sec.Name.decode("latin-1", errors="ignore").strip("\x00")
                sec_entropy = sec.get_entropy()
                is_packed = sec_entropy >= 7.2 or any(p in sec_name.lower() for p in ("upx", "vmp", "themida"))
                if is_packed:
                    has_packed_sections = True
                sections.append({
                    "name": sec_name,
                    "virtual_size": sec.Misc_VirtualSize,
                    "raw_size": sec.SizeOfRawData,
                    "entropy": round(sec_entropy, 3),
                    "is_packed": is_packed,
                })

            # 3. Imported DLLs and APIs
            imports_summary: dict[str, list[str]] = {}
            if hasattr(pe, "DIRECTORY_ENTRY_IMPORT"):
                for entry in pe.DIRECTORY_ENTRY_IMPORT:
                    dll_name = entry.dll.decode("latin-1", errors="ignore").lower()
                    func_names: list[str] = []
                    for imp in entry.imports:
                        if imp.name:
                            func_names.append(imp.name.decode("latin-1", errors="ignore"))
                    imports_summary[dll_name] = func_names[:10]

            # 4. Security Mitigations
            dll_char = pe.OPTIONAL_HEADER.DllCharacteristics
            aslr_enabled = bool(dll_char & 0x0040)  # IMAGE_DLLCHARACTERISTICS_DYNAMIC_BASE
            dep_enabled = bool(dll_char & 0x0100)   # IMAGE_DLLCHARACTERISTICS_NX_COMPAT
            seh_enabled = not bool(dll_char & 0x0400) # IMAGE_DLLCHARACTERISTICS_NO_SEH

            mitigations = {
                "aslr_enabled": aslr_enabled,
                "dep_enabled": dep_enabled,
                "seh_enabled": seh_enabled,
            }

            findings = {
                "machine": machine,
                "architecture": "x64 (64-bit)" if is_64bit else "x86 (32-bit)",
                "entry_point": entry_point,
                "image_base": image_base,
                "compile_timestamp": compile_timestamp,
                "sections_count": len(sections),
                "sections": sections,
                "has_packed_sections": has_packed_sections,
                "imported_dlls": list(imports_summary.keys()),
                "sample_imports": imports_summary,
                "security_mitigations": mitigations,
            }

            if has_packed_sections:
                recommendations.append(
                    "Detected high-entropy or recognized packer section names (e.g. UPX). Binary is likely packed."
                )

            desc = (
                f"PE binary '{file_info.filename}' analyzed "
                f"(ASLR: {aslr_enabled}, DEP: {dep_enabled}, Packed: {has_packed_sections})."
            )
            evidence_items.append(
                EvidenceItem(
                    category="BINARY",
                    title=f"Windows PE Binary: {'x64' if is_64bit else 'x86'} (Entry: {entry_point})",
                    description=desc,
                    raw_data=findings,
                    severity="HIGH" if has_packed_sections else "INFO",
                    weight=7.0,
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
