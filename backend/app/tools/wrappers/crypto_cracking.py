"""
============================================
Cryptography & Cracking Tool Wrappers
============================================
Implements wrappers for:
- hashid
- john (John the Ripper)
- hashcat
- yara
============================================
"""

import re
from typing import Any

from app.tools.base import BaseToolWrapper


class HashIdToolWrapper(BaseToolWrapper):
    name = "hashid"
    category = "Cryptography"
    description = "Identifies cryptographic hash algorithms from ciphertext digests"
    risk_level = "LOW"
    default_timeout = 30
    allowed_args = ["-m", "-j", "-e"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["hashid", "-m"]
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        hash_types = re.findall(r"\[\+\]\s+([a-zA-Z0-9_\-/\s]+)(?:\[Hashcat Mode:\s*(\d+)\])?", stdout)
        candidates = []
        for h, mode in hash_types:
            candidates.append({"name": h.strip(), "hashcat_mode": mode if mode else None})
        return {
            "candidate_hashes_count": len(candidates),
            "candidates": candidates[:10],
        }

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        if parsed.get("candidates"):
            top = parsed["candidates"][0]["name"]
            return [f"Most probable hash type is '{top}'. Prepare wordlist attack via hashcat or john."]
        return ["Hash could not be mapped to standard digest lengths."]


class JohnToolWrapper(BaseToolWrapper):
    name = "john"
    category = "Password Recovery"
    description = "Cracks password hashes using dictionary and rule-based attacks"
    risk_level = "MEDIUM"
    default_timeout = 60
    allowed_args = ["--wordlist", "--format", "--show", "--rules"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["john", "--max-run-time=30"]
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        cracked = []
        for line in stdout.splitlines():
            if ":" in line:
                cracked.append(line.strip())
        return {
            "cracked_count": len(cracked),
            "cracked_hashes": cracked,
            "raw_output": stdout[:800],
        }


class HashcatToolWrapper(BaseToolWrapper):
    name = "hashcat"
    category = "Password Recovery"
    description = "GPU/CPU accelerated hash cracking utility"
    risk_level = "MEDIUM"
    default_timeout = 60
    allowed_args = ["-m", "-a", "-O", "--show", "-w"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["hashcat", "--runtime=30"]
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        return {
            "status": "Hashcat execution finished.",
            "raw_output": stdout[:1000],
        }


class YaraToolWrapper(BaseToolWrapper):
    name = "yara"
    category = "Threat Detection"
    description = "Pattern matching engine identifying malware signatures and rules"
    risk_level = "LOW"
    default_timeout = 40
    allowed_args = ["-m", "-s", "-w", "-r"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        # Uses built-in rule or default ruleset
        cmd = ["yara", "-s"]
        if target_file:
            cmd.extend(["rules/ctf.yar", target_file])
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        matched_rules = re.findall(r"^([a-zA-Z0-9_]+)\s+(.*)$", stdout, re.MULTILINE)
        return {
            "matches_count": len(matched_rules),
            "matched_rules": [m[0] for m in matched_rules],
        }
