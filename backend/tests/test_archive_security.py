"""
============================================
Archive Extraction & Security Tests
============================================
Verifies:
- Path validator strictly defends against Zip Slip (CWE-22)
- ZIP archive unpacking with preserved subdirectories
- TAR and GZ archive unpacking
- 7z archive unpacking
- Decompression Bomb (Zip Bomb) protections
============================================
"""

import io
import tarfile
import zipfile
from pathlib import Path

import py7zr
import pytest

from app.core.exceptions import BadRequestError
from app.utils.path_validator import is_safe_path, validate_safe_path
from app.utils.secure_extractor import SecureExtractor


class TestArchiveSecurityAndExtraction:
    """Test suite for archive handling and path traversal defense."""

    def test_path_validator_detects_traversal(self, tmp_path: Path):
        """Validates that path escaping the base directory is caught."""
        base_dir = tmp_path / "sandbox"
        base_dir.mkdir()

        # Safe paths
        safe_file = base_dir / "uploads" / "binary.elf"
        assert is_safe_path(base_dir, safe_file) is True
        assert validate_safe_path(base_dir, safe_file) == safe_file.resolve()

        # Malicious paths attempting escape
        malicious_file = base_dir / ".." / "escaped.txt"
        assert is_safe_path(base_dir, malicious_file) is False
        with pytest.raises(BadRequestError) as exc:
            validate_safe_path(base_dir, malicious_file)
        assert "Zip Slip detected" in str(exc.value)

    def test_zip_slip_attack_prevention(self, tmp_path: Path):
        """
        Creates a weaponized Zip Slip archive with a member targeting '../../evil.sh'
        and asserts that SecureExtractor blocks the extraction.
        """
        dest_dir = tmp_path / "extraction_target"
        dest_dir.mkdir()

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zf:
            # Inject Zip Slip path
            zf.writestr("../../evil.sh", b"echo hacked > /tmp/hacked")
        zip_buffer.seek(0)

        malicious_zip = tmp_path / "zip_slip.zip"
        malicious_zip.write_bytes(zip_buffer.getvalue())

        extractor = SecureExtractor()
        with pytest.raises(BadRequestError) as exc:
            extractor.extract_archive(malicious_zip, dest_dir)
        assert "Zip Slip detected" in str(exc.value)

    def test_safe_zip_extraction(self, tmp_path: Path):
        """Verifies extracting a legitimate ZIP archive with nested folders."""
        dest_dir = tmp_path / "zip_out"
        dest_dir.mkdir()

        zip_path = tmp_path / "test.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("notes.txt", "Challenge notes")
            zf.writestr("src/main.c", "#include <stdio.h>\nint main(){}")

        extractor = SecureExtractor()
        files = extractor.extract_archive(zip_path, dest_dir)

        assert "notes.txt" in files
        assert (dest_dir / "notes.txt").read_text() == "Challenge notes"
        assert (dest_dir / "src" / "main.c").exists()

    def test_safe_tar_extraction(self, tmp_path: Path):
        """Verifies extracting a legitimate TAR archive."""
        dest_dir = tmp_path / "tar_out"
        dest_dir.mkdir()

        tar_path = tmp_path / "test.tar"
        with tarfile.open(tar_path, "w") as tf:
            info = tarfile.TarInfo("evidence.pcap")
            data = b"\xd4\xc3\xb2\xa1packet_stream"
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))

        extractor = SecureExtractor()
        files = extractor.extract_archive(tar_path, dest_dir)

        assert "evidence.pcap" in files
        assert (dest_dir / "evidence.pcap").read_bytes() == data

    def test_safe_7z_extraction(self, tmp_path: Path):
        """Verifies extracting a 7-Zip archive."""
        dest_dir = tmp_path / "7z_out"
        dest_dir.mkdir()

        sevenz_path = tmp_path / "sample.7z"
        with py7zr.SevenZipFile(sevenz_path, "w") as archive:
            bio = io.BytesIO(b"ELF binary payload")
            archive.writef(bio, "exploit.bin")

        extractor = SecureExtractor()
        files = extractor.extract_archive(sevenz_path, dest_dir)

        assert "exploit.bin" in files
        assert (dest_dir / "exploit.bin").read_bytes() == b"ELF binary payload"

    def test_zip_bomb_file_count_guard(self, tmp_path: Path):
        """Archive exceeding maximum member file count triggers protection."""
        dest_dir = tmp_path / "bomb_out"
        dest_dir.mkdir()

        zip_path = tmp_path / "too_many_files.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            for i in range(15):
                zf.writestr(f"file_{i}.txt", f"data {i}")

        extractor = SecureExtractor(max_file_count=10)
        with pytest.raises(BadRequestError) as exc:
            extractor.extract_archive(zip_path, dest_dir)
        assert "contains too many files" in str(exc.value)

    def test_zip_bomb_uncompressed_size_guard(self, tmp_path: Path):
        """Archive exceeding uncompressed size limit triggers protection."""
        dest_dir = tmp_path / "bomb_out_size"
        dest_dir.mkdir()

        zip_path = tmp_path / "oversized.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("large.txt", b"0" * 50000)

        extractor = SecureExtractor(max_total_size=1000)  # max 1000 bytes
        with pytest.raises(BadRequestError) as exc:
            extractor.extract_archive(zip_path, dest_dir)
        assert "exceeds maximum limit" in str(exc.value)
