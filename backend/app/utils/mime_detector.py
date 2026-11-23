"""
============================================
MIME & File Type Detector Utility
============================================
Detects file MIME types through magic bytes inspection and file extensions.
Accurately identifies binaries (ELF, PE, Mach-O), archives (ZIP, 7z, TAR, GZ, RAR),
network captures (PCAP, PCAPNG), images, and documents.
============================================
"""

import mimetypes
from pathlib import Path

import filetype

# Magic byte signatures for cybersecurity files not covered by standard mimetypes
MAGIC_SIGNATURES: list[tuple[bytes, str]] = [
    (b"\x7fELF", "application/x-executable"),                 # Linux ELF binary
    (b"MZ", "application/x-dosexec"),                         # Windows PE/EXE/DLL
    (b"\xd4\xc3\xb2\xa1", "application/vnd.tcpdump.pcap"),    # PCAP (little-endian)
    (b"\xa1\xb2\xc3\xd4", "application/vnd.tcpdump.pcap"),    # PCAP (big-endian)
    (b"\x0a\x0d\x0d\x0a", "application/x-pcapng"),            # PCAPNG
    (b"7z\xbc\xaf\x27\x1c", "application/x-7z-compressed"),  # 7-Zip
    (b"Rar!\x1a\x07", "application/x-rar-compressed"),        # RAR
    (b"\x1f\x8b", "application/gzip"),                        # GZIP
    (b"PK\x03\x04", "application/zip"),                       # ZIP
    (b"%PDF-", "application/pdf"),                            # PDF
    (b"\x89PNG\r\n\x1a\n", "image/png"),                      # PNG
    (b"\xff\xd8\xff", "image/jpeg"),                          # JPEG
]


def detect_mime_type(filename: str, header_bytes: bytes | None = None) -> str:
    """
    Detects the MIME type of a file using magic bytes inspection and extension lookup.

    Args:
        filename: Name of the file with extension
        header_bytes: First 32+ bytes of file content

    Returns:
        MIME type string e.g. 'application/x-executable', 'application/zip'
    """
    # 1. Check custom security magic signatures
    if header_bytes and len(header_bytes) >= 2:
        for magic, mime in MAGIC_SIGNATURES:
            if header_bytes.startswith(magic):
                return mime

    # 2. Check filetype library
    if header_bytes:
        kind = filetype.guess(header_bytes)
        if kind is not None:
            return kind.mime

    # 3. Fallback to extension-based guess
    ext_mime, _ = mimetypes.guess_type(filename)
    if ext_mime:
        return ext_mime

    # 4. Binary extension fallbacks
    ext = Path(filename).suffix.lower().lstrip(".")
    extension_map = {
        "elf": "application/x-executable",
        "exe": "application/x-dosexec",
        "dll": "application/x-dosexec",
        "so": "application/x-sharedlib",
        "pcap": "application/vnd.tcpdump.pcap",
        "pcapng": "application/x-pcapng",
        "7z": "application/x-7z-compressed",
        "rar": "application/x-rar-compressed",
        "tar": "application/x-tar",
        "gz": "application/gzip",
        "zip": "application/zip",
        "bin": "application/octet-stream",
    }
    return extension_map.get(ext, "application/octet-stream")


def is_archive_mime_or_ext(filename: str, mime_type: str) -> bool:
    """Determines whether a file is an unpackable archive format."""
    archive_mimes = {
        "application/zip",
        "application/x-zip-compressed",
        "application/x-tar",
        "application/gzip",
        "application/x-gzip",
        "application/x-7z-compressed",
        "application/x-rar-compressed",
        "application/x-bzip2",
    }
    if mime_type in archive_mimes:
        return True

    archive_extensions = {".zip", ".tar", ".gz", ".tgz", ".7z", ".rar", ".bz2", ".xz"}
    return Path(filename).suffix.lower() in archive_extensions
