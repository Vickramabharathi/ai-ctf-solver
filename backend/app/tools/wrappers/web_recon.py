"""
============================================
Web & Reconnaissance Tool Wrappers
============================================
Implements wrappers for:
- nmap
- gobuster
- ffuf
- sqlmap
============================================
"""

import re
from typing import Any

from app.tools.base import BaseToolWrapper


class NmapToolWrapper(BaseToolWrapper):
    name = "nmap"
    category = "Reconnaissance & Ports"
    description = "Network port scanner and service detection utility"
    risk_level = "MEDIUM"
    default_timeout = 60
    network_enabled = True
    allowed_args = ["-sT", "-sV", "-sC", "-Pn", "-p", "-T4", "-oX"]
    forbidden_args = ["--interactive", "--script=exploit", "-sS", "-O"]  # Avoid raw raw socket roots

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        target = target_file or "127.0.0.1"
        cmd = ["nmap", "-sT", "-Pn", "-T4"]
        for a in user_args:
            if a in self.allowed_args:
                cmd.append(a)
        cmd.append(target)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        open_ports = re.findall(r"(\d+)/(tcp|udp)\s+open\s+([^\s]+)", stdout)
        ports = [{"port": int(p[0]), "proto": p[1], "service": p[2]} for p in open_ports]
        return {
            "open_ports_count": len(ports),
            "ports": ports,
            "raw_output": stdout[:800],
        }

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        ports = [p["port"] for p in parsed.get("ports", [])]
        recs = []
        if 80 in ports or 443 in ports or 8080 in ports:
            recs.append("Web services detected. Inspect HTTP routes with gobuster or ffuf.")
        if 22 in ports:
            recs.append("SSH service open.")
        return recs


class GobusterToolWrapper(BaseToolWrapper):
    name = "gobuster"
    category = "Web Security"
    description = "Directory, DNS, and vhost brute-forcing utility"
    risk_level = "MEDIUM"
    default_timeout = 60
    network_enabled = True
    allowed_args = ["dir", "dns", "-u", "-w", "-x", "-t", "-k", "-b"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        url = target_file or "http://127.0.0.1"
        return ["gobuster", "dir", "-u", url, "-w", "wordlists/common.txt", "-t", "10"]

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        endpoints = re.findall(r"(=>|\s)\s*(/[a-zA-Z0-9_\-./]+)\s+\(Status:\s*(\d+)\)", stdout)
        discovered = [{"path": e[1], "status": int(e[2])} for e in endpoints]
        return {
            "discovered_paths_count": len(discovered),
            "paths": discovered[:25],
        }


class FfufToolWrapper(BaseToolWrapper):
    name = "ffuf"
    category = "Web Security"
    description = "Fast web fuzzer for parameter discovery and endpoint fuzzing"
    risk_level = "MEDIUM"
    default_timeout = 60
    network_enabled = True
    allowed_args = ["-u", "-w", "-mc", "-t", "-sf", "-ac"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        url = target_file or "http://127.0.0.1/FUZZ"
        return ["ffuf", "-u", url, "-w", "wordlists/common.txt", "-ac", "-t", "10"]

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        return {
            "status": "FFUF fuzzing complete.",
            "raw_output": stdout[:800],
        }


class SqlmapToolWrapper(BaseToolWrapper):
    name = "sqlmap"
    category = "Web Security"
    description = "Automated SQL injection and database vulnerability scanner"
    risk_level = "HIGH"
    default_timeout = 90
    network_enabled = True
    allowed_args = ["-u", "-r", "--batch", "--dbs", "--tables", "--dump", "--technique", "--level", "--risk"]
    forbidden_args = ["--os-shell", "--os-cmd", "--os-pwn", "--sql-shell"]  # Prevent dangerous OS shell escapes

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        target = target_file or "http://127.0.0.1?id=1"
        # Always enforce --batch to ensure non-interactive headless execution
        return ["sqlmap", "-u", target, "--batch", "--technique=BEUST", "--smart"]

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        is_vulnerable = "is vulnerable" in stdout or "sqlmap identified the following injection points" in stdout
        dbs = re.findall(r"\[\*\]\s+([a-zA-Z0-9_]+)", stdout)

        return {
            "vulnerable": is_vulnerable,
            "databases_found": dbs[:10],
            "raw_summary": stdout[:1000],
        }

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        if parsed.get("vulnerable"):
            return ["SQL Injection vulnerability CONFIRMED. Validate input sanitization and parameterized queries."]
        return ["Target does not appear directly vulnerable under current heuristic payload tests."]
