"""
============================================
Metadata Service Unit Tests
============================================
Tests comprehensive technical file intelligence gathering:
hashes, entropy, MIME detection, encoding, and permissions.
============================================
"""

from pathlib import Path

from app.services.metadata_service import MetadataService


class TestMetadataService:
    """Tests FileIntelligence gathering and hash generation."""

    def test_collect_text_file_intelligence(self, tmp_path: Path):
        """Extracts complete metadata from a plain text file."""
        sample_file = tmp_path / "challenge_notes.txt"
        sample_file.write_text("CTF Flag: flag{test_flag_abc123}\nDifficulty: Hard\n", encoding="utf-8")

        info = MetadataService.collect_file_intelligence(str(sample_file), workspace_root=str(tmp_path))

        assert info.filename == "challenge_notes.txt"
        assert info.extension == ".txt"
        assert info.is_text is True
        assert info.is_binary is False
        assert len(info.sha256) == 64
        assert len(info.sha1) == 40
        assert len(info.md5) == 32
        assert len(info.crc32) == 8
        assert info.entropy > 0.0
        assert info.mime_type.startswith("text/") or info.mime_type == "text/plain"

    def test_collect_binary_file_intelligence(self, tmp_path: Path):
        """Extracts metadata from a binary payload."""
        sample_file = tmp_path / "payload.bin"
        sample_file.write_bytes(b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 100)

        info = MetadataService.collect_file_intelligence(str(sample_file))

        assert info.filename == "payload.bin"
        assert info.is_binary is True
        assert info.magic_bytes.startswith("7f454c46")
        assert info.mime_type == "application/x-executable"
