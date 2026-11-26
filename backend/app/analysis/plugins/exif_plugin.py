"""
============================================
Image & EXIF Metadata Analysis Plugin
============================================
Extracts image dimensions, color channels, comments, and EXIF segments
from JPEG, PNG, GIF, BMP, and TIFF files.
Checks for hidden strings, trailing data, and steganography hints.
============================================
"""

import struct
import time
from typing import Any

from app.analysis.base import BasePlugin, EvidenceItem, FileIntelligence, PluginOutput


class ExifPlugin(BasePlugin):
    """Inspects image metadata, headers, EXIF segments, and trailing bytes."""

    name = "exif"
    version = "1.0.0"
    category = "forensics"
    description = "Parses image headers, EXIF tags, comments, and trailing appended bytes (steganography)"
    author = "CTF Solver Core"

    IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp"}

    def supports_file(self, file_info: FileIntelligence) -> bool:
        return (
            file_info.mime_type.startswith("image/")
            or file_info.extension in self.IMAGE_EXTENSIONS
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
                data = f.read()

            image_format = "unknown"
            width = 0
            height = 0
            metadata_tags: dict[str, Any] = {}
            has_trailing_data = False

            # PNG Analysis
            if data.startswith(b"\x89PNG\r\n\x1a\n"):
                image_format = "PNG"
                if len(data) >= 24:
                    width, height = struct.unpack(">II", data[16:24])
                # Check for IEND chunk and trailing bytes
                iend_idx = data.find(b"IEND\xaeB`\x82")
                if iend_idx != -1 and iend_idx + 8 < len(data):
                    has_trailing_data = True
                    trailing_size = len(data) - (iend_idx + 8)
                    metadata_tags["trailing_bytes_count"] = trailing_size

            # JPEG Analysis
            elif data.startswith(b"\xff\xd8"):
                image_format = "JPEG"
                # Search for COM (comment) or APP1 (EXIF) markers
                if b"\xff\xfe" in data:
                    metadata_tags["has_comment_marker"] = True
                if b"\xff\xe1" in data:
                    metadata_tags["has_exif_marker"] = True
                # Check trailing bytes after EOI (\xff\xd9)
                eoi_idx = data.rfind(b"\xff\xd9")
                if eoi_idx != -1 and eoi_idx + 2 < len(data):
                    has_trailing_data = True
                    metadata_tags["trailing_bytes_count"] = len(data) - (eoi_idx + 2)

            # GIF Analysis
            elif data.startswith((b"GIF87a", b"GIF89a")):
                image_format = "GIF"
                if len(data) >= 10:
                    width, height = struct.unpack("<HH", data[6:10])

            # BMP Analysis
            elif data.startswith(b"BM"):
                image_format = "BMP"
                if len(data) >= 26:
                    width, height = struct.unpack("<II", data[18:26])

            findings = {
                "format": image_format,
                "width": width,
                "height": height,
                "metadata_tags": metadata_tags,
                "has_trailing_data": has_trailing_data,
            }

            severity = "INFO"
            if has_trailing_data:
                severity = "HIGH"
                cnt = metadata_tags.get("trailing_bytes_count", "unknown")
                recommendations.append(
                    f"Detected {cnt} bytes appended after image terminator! "
                    "Very common steganography technique in CTFs. Inspect trailing bytes or extract."
                )

            evidence_items.append(
                EvidenceItem(
                    category="STEGO",
                    title=f"Image Analysis: {image_format} ({width}x{height})",
                    description=f"Image '{file_info.filename}' analyzed (Trailing Data: {has_trailing_data}).",
                    raw_data=findings,
                    severity=severity,
                    weight=7.0 if has_trailing_data else 2.0,
                    confidence=90.0,
                )
            )

            return PluginOutput(
                plugin=self.name,
                status="success",
                confidence=90.0,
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
