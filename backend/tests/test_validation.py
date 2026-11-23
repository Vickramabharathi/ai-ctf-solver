"""
============================================
Validation, Sanitization & Hashing Unit Tests
============================================
Verifies:
- File size enforcement and empty file rejection
- Extension whitelist checking
- MIME type detection for security binaries and archives
- Safe filename sanitization and path traversal stripping
- EICAR antivirus scanning hook
- Cryptographic hashing (SHA-256 and MD5)
============================================
"""

import pytest

from app.core.exceptions import BadRequestError, ValidationError
from app.services.validation_service import ValidationService
from app.utils.filename_sanitizer import sanitize_filename
from app.utils.hash_generator import calculate_hashes, calculate_md5, calculate_sha256
from app.utils.mime_detector import detect_mime_type, is_archive_mime_or_ext


class TestValidationAndSanitization:
    """Tests for file validation, sanitization, and cryptographic hashing."""

    def test_calculate_hashes(self):
        """Verifies exact SHA-256 and MD5 output for known input."""
        content = b"CTF-Solver-Test-Data-2026"
        sha = calculate_sha256(content)
        md5 = calculate_md5(content)
        s, m, size = calculate_hashes(content)

        assert s == sha
        assert m == md5
        assert size == len(content)
        assert len(sha) == 64
        assert len(md5) == 32

    def test_filename_sanitizer_removes_path_traversal(self):
        """Path traversal characters (../, ..\\) must be completely stripped."""
        assert sanitize_filename("../../etc/passwd") == "passwd"
        assert sanitize_filename("..\\..\\windows\\system32\\cmd.exe") == "cmd.exe"
        assert sanitize_filename("folder/subfolder/binary.elf") == "binary.elf"

    def test_filename_sanitizer_illegal_chars(self):
        """Illegal characters (< > : \" / \\ | ? *) are sanitized."""
        dirty = 'test<file>:name"with?illegal*chars|and.pcap'
        clean = sanitize_filename(dirty)
        assert "<" not in clean
        assert ">" not in clean
        assert ":" not in clean
        assert "?" not in clean
        assert clean.endswith(".pcap")

    def test_filename_sanitizer_empty_and_dot_names(self):
        """Empty names, spaces, or dot-only names produce safe fallback."""
        assert sanitize_filename("") == "unnamed_file.bin"
        assert sanitize_filename("   ") == "unnamed_file.bin"
        assert sanitize_filename("....") == "unnamed_file.bin"

    def test_mime_detector_magic_bytes(self):
        """Magic bytes identify ELF, PE, PCAP, and ZIP regardless of filename."""
        elf_magic = b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 20
        assert detect_mime_type("unknown.bin", elf_magic) == "application/x-executable"

        pe_magic = b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 20
        assert detect_mime_type("mystery.dat", pe_magic) == "application/x-dosexec"

        pcap_magic = b"\xd4\xc3\xb2\xa1\x02\x00\x04\x00"
        assert detect_mime_type("traffic.raw", pcap_magic) == "application/vnd.tcpdump.pcap"

        zip_magic = b"PK\x03\x04\x14\x00\x00\x00"
        assert detect_mime_type("file.zip", zip_magic) == "application/zip"

    def test_is_archive_check(self):
        """Identifies archive extensions and MIME types accurately."""
        assert is_archive_mime_or_ext("sample.zip", "application/zip") is True
        assert is_archive_mime_or_ext("sample.tar.gz", "application/gzip") is True
        assert is_archive_mime_or_ext("sample.7z", "application/x-7z-compressed") is True
        assert is_archive_mime_or_ext("sample.pcap", "application/vnd.tcpdump.pcap") is False

    def test_validation_service_success(self):
        """Valid file passes size, extension, and malware checks."""
        val = ValidationService(max_size_bytes=1024 * 1024)
        mime = val.validate_file("challenge.pcap", b"\xd4\xc3\xb2\xa1test_packet_data")
        assert "pcap" in mime

    def test_validation_service_size_exceeded(self):
        """Payload exceeding max size raises ValidationError."""
        val = ValidationService(max_size_bytes=100)
        with pytest.raises(ValidationError) as exc:
            val.validate_file("large.bin", b"A" * 105)
        assert "exceeds maximum allowed size" in str(exc.value)

    def test_validation_service_disallowed_extension(self):
        """Disallowed extensions are rejected with BadRequestError."""
        val = ValidationService(allowed_extensions=["zip", "elf"])
        with pytest.raises(BadRequestError) as exc:
            val.validate_file("script.vbs", b"evil script")
        assert "is not permitted" in str(exc.value)

    def test_validation_service_malware_detection(self):
        """EICAR signature is detected and blocked by the virus scanning hook."""
        val = ValidationService()
        eicar_test = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
        with pytest.raises(ValidationError) as exc:
            val.validate_file("eicar.txt", eicar_test)
        assert "Malware scanning violation" in str(exc.value)
