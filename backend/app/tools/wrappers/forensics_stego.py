"""
============================================
Forensics & Steganography Tool Wrappers
============================================
Implements wrappers for:
- binwalk
- foremost
- scalpel
- tshark (wireshark offline)
- volatility
============================================
"""

import re
from typing import Any

from app.tools.base import BaseToolWrapper


class BinwalkToolWrapper(BaseToolWrapper):
    name = "binwalk"
    category = "Forensics"
    description = "Scans files for embedded files, archives, and compressed data segments"
    risk_level = "LOW"
    default_timeout = 60
    allowed_args = ["-B", "-E", "-I", "--dd", "-v"]
    forbidden_args = ["--run-as=root"]

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["binwalk", "-B"]
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        signatures = []
        for line in stdout.splitlines():
            match = re.match(r"^(\d+)\s+(0x[0-9a-fA-F]+)\s+(.*)$", line.strip())
            if match:
                signatures.append({
                    "decimal_offset": int(match.group(1)),
                    "hex_offset": match.group(2),
                    "description": match.group(3),
                })
        return {
            "embedded_files_found": len(signatures),
            "signatures": signatures,
        }

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        if parsed.get("embedded_files_found", 0) > 0:
            return ["Embedded archives or files identified. Run extraction tools (foremost/dd)."]
        return ["No common embedded file signatures found at standard offsets."]


class ForemostToolWrapper(BaseToolWrapper):
    name = "foremost"
    category = "Forensics"
    description = "Recovers and carves files based on headers, footers, and data structures"
    risk_level = "LOW"
    default_timeout = 60
    allowed_args = ["-v", "-t", "all", "jpg", "png", "gif", "pdf", "zip"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["foremost", "-T", "-o", "output/foremost"]
        if target_file:
            cmd.extend(["-i", target_file])
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        return {
            "status": "Foremost carving completed into output/foremost directory.",
            "raw_log": stdout[:1000],
        }


class ScalpelToolWrapper(BaseToolWrapper):
    name = "scalpel"
    category = "Forensics"
    description = "High-performance file carving tool for raw disk and memory images"
    risk_level = "LOW"
    default_timeout = 60
    allowed_args = ["-o", "-v"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["scalpel", "-o", "output/scalpel"]
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        return {
            "status": "Scalpel carving complete.",
            "raw_log": stdout[:1000],
        }


class TsharkToolWrapper(BaseToolWrapper):
    name = "tshark"
    category = "Network Forensics"
    description = "Analyzes offline packet captures (PCAP/PCAPNG), protocols, and streams"
    risk_level = "LOW"
    default_timeout = 60
    allowed_args = ["-r", "-Y", "-T", "fields", "-e", "ip.src", "-e", "ip.dst", "-c", "-z"]
    forbidden_args = ["-i", "-w"]  # No live capture, only offline -r reading

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["tshark"]
        if target_file:
            cmd.extend(["-r", target_file])
        # Default summary if no display filter provided
        if "-c" not in user_args:
            cmd.extend(["-c", "50"])  # Limit to 50 packets by default
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        lines = stdout.splitlines()
        protocols = set()
        for ln in lines:
            parts = ln.split()
            if len(parts) >= 5:
                protocols.add(parts[4])
        return {
            "total_packets_parsed": len(lines),
            "observed_protocols": list(protocols),
            "sample_packets": lines[:20],
        }

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        return ["Follow HTTP, TCP, or DNS streams to inspect cleartext payload transmissions."]


class VolatilityToolWrapper(BaseToolWrapper):
    name = "volatility"
    category = "Memory Forensics"
    description = "Extracts artifacts from volatile memory (RAM) dumps"
    risk_level = "LOW"
    default_timeout = 90
    allowed_args = ["-f", "windows.pslist", "windows.netscan", "windows.cmdline", "linux.pslist"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["vol", "-f", target_file or "memory.raw"]
        cmd.extend(user_args or ["windows.pslist"])
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        lines = stdout.splitlines()
        return {
            "lines_extracted": len(lines),
            "sample_output": lines[:30],
        }
