"""
============================================
Static Analysis Plugins Unit Tests
============================================
Verifies independent execution of analysis plugins:
FilePlugin, StringsPlugin, FileEntropyPlugin, IOCPlugin,
HashIDPlugin, BinwalkPlugin, PDFPlugin, ExifPlugin, YaraPlugin.
============================================
"""

from pathlib import Path

import pytest

from app.analysis.plugins.binwalk_plugin import BinwalkPlugin
from app.analysis.plugins.entropy_plugin import FileEntropyPlugin
from app.analysis.plugins.exif_plugin import ExifPlugin
from app.analysis.plugins.file_plugin import FilePlugin
from app.analysis.plugins.hashid_plugin import HashIDPlugin
from app.analysis.plugins.ioc_plugin import IOCPlugin
from app.analysis.plugins.pdf_plugin import PDFPlugin
from app.analysis.plugins.strings_plugin import StringsPlugin
from app.analysis.plugins.yara_plugin import YaraPlugin
from app.analysis.registry import analyzer_registry
from app.services.metadata_service import MetadataService


class TestStaticAnalysisPlugins:
    """Tests all modular static analysis plugins."""

    def test_registry_contains_plugins(self):
        """Ensures all standard plugins are loaded in global registry."""
        plugins = analyzer_registry.list_all()
        plugin_names = {p.name for p in plugins}

        assert "file" in plugin_names
        assert "strings" in plugin_names
        assert "entropy" in plugin_names
        assert "ioc" in plugin_names
        assert "hashid" in plugin_names
        assert "elf" in plugin_names
        assert "pe" in plugin_names
        assert "binwalk" in plugin_names
        assert "pdf" in plugin_names
        assert "exif" in plugin_names
        assert "office" in plugin_names
        assert "yara" in plugin_names

    @pytest.mark.asyncio
    async def test_file_plugin(self, tmp_path: Path):
        """Tests FilePlugin identification and format description."""
        p = tmp_path / "test.txt"
        p.write_text("Test plain text file content")
        info = MetadataService.collect_file_intelligence(str(p))

        plugin = FilePlugin()
        assert plugin.supports_file(info) is True

        output = await plugin.analyze(str(p), info)
        assert output.status == "success"
        assert output.confidence >= 90.0
        assert "format_description" in output.findings

    @pytest.mark.asyncio
    async def test_strings_plugin(self, tmp_path: Path):
        """Tests extraction of ASCII and interesting keywords."""
        p = tmp_path / "binary_sample.bin"
        p.write_bytes(b"\x00\x00\x00flag{strings_extracted_success}\x00\x00admin_password_123\x00\x00")
        info = MetadataService.collect_file_intelligence(str(p))

        plugin = StringsPlugin()
        assert plugin.supports_file(info) is True

        output = await plugin.analyze(str(p), info)
        assert output.status == "success"
        assert output.findings["interesting_strings_count"] >= 1
        assert any("flag{" in s for s in output.findings["interesting_strings"])

    @pytest.mark.asyncio
    async def test_entropy_plugin(self, tmp_path: Path):
        """Tests entropy evaluation and packing detection."""
        p = tmp_path / "random.bin"
        p.write_bytes(bytes(range(256)) * 4)
        info = MetadataService.collect_file_intelligence(str(p))

        plugin = FileEntropyPlugin()
        output = await plugin.analyze(str(p), info)
        assert output.status == "success"
        assert output.findings["overall_entropy"] >= 7.0

    @pytest.mark.asyncio
    async def test_ioc_plugin(self, tmp_path: Path):
        """Tests IOC and CTF flag discovery."""
        p = tmp_path / "clues.txt"
        p.write_text("Found flag: flag{CTF_W1NN3R_2026} and IP: 10.10.10.10")
        info = MetadataService.collect_file_intelligence(str(p))

        plugin = IOCPlugin()
        output = await plugin.analyze(str(p), info)
        assert output.status == "success"
        assert output.findings["flags_count"] == 1
        assert "flag{CTF_W1NN3R_2026}" in output.findings["flags"]

    @pytest.mark.asyncio
    async def test_hashid_plugin(self, tmp_path: Path):
        """Tests identification of MD5 and bcrypt hashes."""
        p = tmp_path / "hashes.txt"
        p.write_text("5d41402abc4b2a76b9719d911017c592\n$2a$12$e8N8Q/jJ.P.e6vE2YfT62.o3mS6q0qKqU6j2uKqYyYyYyYyYyYyYy\n")
        info = MetadataService.collect_file_intelligence(str(p))

        plugin = HashIDPlugin()
        output = await plugin.analyze(str(p), info)
        assert output.status == "success"
        assert output.findings["identified_hashes_count"] >= 1

    @pytest.mark.asyncio
    async def test_binwalk_embedded_plugin(self, tmp_path: Path):
        """Tests detection of embedded ZIP inside image bytes."""
        p = tmp_path / "stego.jpg"
        # JPEG header + embedded ZIP archive header
        data = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00" + b"\x00" * 50 + b"PK\x03\x04\x14\x00" + b"\x00" * 30
        p.write_bytes(data)
        info = MetadataService.collect_file_intelligence(str(p))

        plugin = BinwalkPlugin()
        output = await plugin.analyze(str(p), info)
        assert output.status == "success"
        assert output.findings["embedded_files_count"] >= 1

    @pytest.mark.asyncio
    async def test_pdf_plugin(self, tmp_path: Path):
        """Tests detection of /JavaScript in PDF."""
        p = tmp_path / "exploit.pdf"
        p.write_bytes(
            b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /OpenAction "
            b"<< /S /JavaScript /JS (app.alert(1);) >> >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF"
        )
        info = MetadataService.collect_file_intelligence(str(p))

        plugin = PDFPlugin()
        output = await plugin.analyze(str(p), info)
        assert output.status == "success"
        assert "/JavaScript" in output.findings["dangerous_keywords_detected"]

    @pytest.mark.asyncio
    async def test_exif_plugin_trailing_data(self, tmp_path: Path):
        """Tests detection of appended bytes after PNG IEND chunk."""
        p = tmp_path / "hidden.png"
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16 + b"IEND\xaeB`\x82" + b"EXTRA_HIDDEN_FLAG_DATA"
        p.write_bytes(png_bytes)
        info = MetadataService.collect_file_intelligence(str(p))

        plugin = ExifPlugin()
        output = await plugin.analyze(str(p), info)
        assert output.status == "success"
        assert output.findings["has_trailing_data"] is True

    @pytest.mark.asyncio
    async def test_yara_plugin(self, tmp_path: Path):
        """Tests detection of NOP sled signature."""
        p = tmp_path / "buffer.bin"
        p.write_bytes(b"\x90" * 64)
        info = MetadataService.collect_file_intelligence(str(p))

        plugin = YaraPlugin()
        output = await plugin.analyze(str(p), info)
        assert output.status == "success"
        assert output.findings["matched_rules_count"] >= 1
