"""
============================================
Binary Analysis Tool Wrappers
============================================
Implements wrappers for:
- readelf
- objdump
- pefile
- pwntools (checksec)
- gdb (batch non-interactive)
============================================
"""

import re
from typing import Any

from app.tools.base import BaseToolWrapper


class ReadelfToolWrapper(BaseToolWrapper):
    name = "readelf"
    category = "Binary Analysis"
    description = "Displays information about ELF format object files"
    risk_level = "LOW"
    default_timeout = 45
    allowed_args = ["-h", "-l", "-S", "-s", "-d", "-A", "-W", "-a"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        args = [a for a in user_args if a in self.allowed_args] or ["-h", "-l"]
        cmd = ["readelf", "-W"] + args
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        arch_match = re.search(r"Machine:\s*(.*)", stdout)
        type_match = re.search(r"Type:\s*(.*)", stdout)
        entry_match = re.search(r"Entry point address:\s*(0x[0-9a-fA-F]+)", stdout)

        sections = re.findall(r"\[\s*(\d+)\]\s+([a-zA-Z0-9_.]+)", stdout)

        return {
            "architecture": arch_match.group(1).strip() if arch_match else "Unknown",
            "elf_type": type_match.group(1).strip() if type_match else "Unknown",
            "entry_point": entry_match.group(1) if entry_match else None,
            "section_count": len(sections),
            "sections": [s[1] for s in sections[:25]],
        }

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        return [f"ELF Target architecture: {parsed.get('architecture')}. Disassemble entry point."]


class ObjdumpToolWrapper(BaseToolWrapper):
    name = "objdump"
    category = "Binary Analysis"
    description = "Disassembles executable sections and displays symbol tables"
    risk_level = "LOW"
    default_timeout = 60
    allowed_args = ["-d", "-D", "-t", "-T", "-r", "-R", "-x", "-M", "intel", "--no-show-raw-insn"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["objdump", "-d", "-M", "intel"]
        for a in user_args:
            if a in self.allowed_args:
                cmd.append(a)
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        functions = re.findall(r"<([a-zA-Z0-9_@.]*)>:", stdout)
        instructions_sample = stdout.splitlines()[:40]

        return {
            "discovered_functions": list(set(functions))[:30],
            "total_functions": len(set(functions)),
            "disassembly_preview": instructions_sample,
        }

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        funcs = parsed.get("discovered_functions", [])
        if "main" in funcs:
            return ["Main function identified. Trace control flow from 'main'."]
        return ["Examine exported and local symbol table."]


class PefileToolWrapper(BaseToolWrapper):
    name = "pefile"
    category = "Binary Analysis"
    description = "Inspects Portable Executable (PE32/PE64) headers, imports, and exports"
    risk_level = "LOW"
    default_timeout = 30
    allowed_args = ["--all", "--sections", "--imports", "--exports"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        # Python wrapper script invocation
        return ["python3", "-m", "pefile", target_file or ""]

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        return {
            "is_pe": "DOS Header" in stdout or "NT Header" in stdout,
            "raw_summary": stdout[:1000],
        }


class PwntoolsToolWrapper(BaseToolWrapper):
    name = "pwntools"
    category = "Binary Exploitation"
    description = "Runs checksec binary hardening inspection (NX, PIE, Canary, RELRO)"
    risk_level = "LOW"
    default_timeout = 30
    allowed_args = ["--file", "--format=json", "--output=json"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["pwn", "checksec"]
        if target_file:
            cmd.extend(["--file", target_file])
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        output = stdout + "\n" + stderr
        canary = "Canary found" in output
        nx = "NX enabled" in output
        pie = "PIE enabled" in output
        relro = "Full RELRO" in output or "Partial RELRO" in output

        return {
            "stack_canary": canary,
            "nx_bit": nx,
            "pie": pie,
            "relro": relro,
            "raw_checksec": output.strip(),
        }

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        recs = []
        if not parsed.get("nx_bit"):
            recs.append("NX is DISABLED: Stack is executable (shellcode injection feasible).")
        if not parsed.get("stack_canary"):
            recs.append("Stack Canaries DISABLED: Buffer overflow return address overwrite feasible.")
        if not parsed.get("pie"):
            recs.append("PIE DISABLED: Code addresses are fixed (simplifies ROP gadgets).")
        return recs


class GdbToolWrapper(BaseToolWrapper):
    name = "gdb"
    category = "Binary Analysis"
    description = "Non-interactive batch mode GDB binary inspection"
    risk_level = "MEDIUM"
    default_timeout = 45
    allowed_args = ["--batch", "-ex"]
    forbidden_args = ["--interactive", "-i", "-tui"]

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        # Strictly batch mode, no interactive execution
        cmd = ["gdb", "--batch", "-ex", "info files"]
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        return {
            "batch_output": stdout[:1500],
            "execution_status": "Batch commands executed non-interactively.",
        }
