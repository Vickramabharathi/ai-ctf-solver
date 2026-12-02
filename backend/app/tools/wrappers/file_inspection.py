"""
============================================
File Inspection Tool Wrappers
============================================
Implements wrappers for:
- file
- strings
- exiftool
- pdfinfo
============================================
"""

import re
from typing import Any

from app.tools.base import BaseToolWrapper


class FileToolWrapper(BaseToolWrapper):
    name = "file"
    category = "Static Analysis"
    description = "Determine file type and MIME encoding via magic bytes"
    risk_level = "LOW"
    default_timeout = 30
    allowed_args = ["-b", "-i", "--mime-type", "-k", "-L"]
    forbidden_args = ["-f", "-m", "-F"]

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        args = [a for a in user_args if a in self.allowed_args]
        cmd = ["file"] + args
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        line = stdout.strip()
        mime_match = re.search(r"mime-type:\s*([^\s;]+)", stdout)
        return {
            "raw_description": line,
            "mime_type": mime_match.group(1) if mime_match else None,
            "is_executable": "executable" in line.lower() or "elf" in line.lower() or "pe32" in line.lower(),
            "is_archive": "archive" in line.lower() or "zip" in line.lower() or "tar" in line.lower(),
        }

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        recs = []
        if parsed.get("is_executable"):
            recs.append("Target is an executable binary. Run 'readelf', 'strings', or decompile with Ghidra.")
        if parsed.get("is_archive"):
            recs.append("Target is a compressed archive. Use 'binwalk' to inspect embedded records.")
        return recs


class StringsToolWrapper(BaseToolWrapper):
    name = "strings"
    category = "Static Analysis"
    description = "Extract printable characters and ASCII/Unicode text sequences"
    risk_level = "LOW"
    default_timeout = 45
    allowed_args = ["-a", "-e", "s", "S", "l", "b", "-n", "-t", "x", "d", "o"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["strings"]
        if "-n" not in user_args:
            cmd.extend(["-n", "6"])  # Default minimum length 6
        cmd.extend(user_args)
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        lines = stdout.splitlines()
        flag_candidates = [ln for ln in lines if any(k in ln.lower() for k in ("flag{", "htb{", "picoctf{", "ctf{"))]
        keywords = ("pass", "key", "admin", "secret", "http://", "https://")
        interesting_strings = [
            ln for ln in lines if any(k in ln.lower() for k in keywords)
        ]

        return {
            "total_strings_count": len(lines),
            "flag_candidates": flag_candidates[:20],
            "interesting_strings": interesting_strings[:30],
            "sample_strings": lines[:25],
        }

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        if parsed.get("flag_candidates"):
            return ["Possible flag pattern discovered directly in binary strings! Verify format."]
        return ["Inspect strings for function names, hardcoded passwords, or decryption routines."]


class ExifToolWrapper(BaseToolWrapper):
    name = "exiftool"
    category = "Steganography & Forensics"
    description = "Read and parse EXIF metadata and trailing file headers"
    risk_level = "LOW"
    default_timeout = 40
    allowed_args = ["-j", "-s", "-G", "-t"]
    forbidden_args = ["-overwrite_original", "-all="]

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["exiftool", "-j"]
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        import json
        metadata: dict[str, Any] = {}
        try:
            records = json.loads(stdout)
            if records and isinstance(records, list):
                metadata = records[0]
        except Exception:
            metadata = {"raw_output": stdout[:500]}

        suspicious_tags = []
        for key in ("Comment", "XPComment", "UserComment", "Artist", "Author", "Copyright"):
            if key in metadata:
                suspicious_tags.append({key: metadata[key]})

        return {
            "metadata_fields_count": len(metadata),
            "suspicious_tags": suspicious_tags,
            "metadata": metadata,
        }

    def get_recommendations(self, parsed: dict[str, Any]) -> list[str]:
        if parsed.get("suspicious_tags"):
            return ["Suspicious text found in comment/artist metadata fields. Possible steganography."]
        return ["Check for trailing data or appended archives at EOF using binwalk."]


class PdfInfoToolWrapper(BaseToolWrapper):
    name = "pdfinfo"
    category = "Document Forensics"
    description = "Extract metadata, page count, and encryption status from PDF files"
    risk_level = "LOW"
    default_timeout = 30
    allowed_args = ["-box", "-meta", "-rawdates"]
    forbidden_args = []

    def build_command(self, target_file: str | None, user_args: list[str]) -> list[str]:
        cmd = ["pdfinfo"] + [a for a in user_args if a in self.allowed_args]
        if target_file:
            cmd.append(target_file)
        return cmd

    def parse_output(self, exit_code: int, stdout: str, stderr: str) -> dict[str, Any]:
        fields: dict[str, str] = {}
        for line in stdout.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                fields[k.strip()] = v.strip()
        return {
            "title": fields.get("Title"),
            "author": fields.get("Author"),
            "creator": fields.get("Creator"),
            "producer": fields.get("Producer"),
            "pages": fields.get("Pages"),
            "encrypted": fields.get("Encrypted", "no") == "yes",
            "pdf_version": fields.get("PDF version"),
        }
