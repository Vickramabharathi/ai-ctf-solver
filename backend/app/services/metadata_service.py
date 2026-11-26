"""
============================================
Metadata & File Intelligence Service
============================================
Extracts comprehensive file intelligence, file properties, cryptographic hashes,
entropy scores, permissions, and MIME determinations for static analysis.
============================================
"""

import hashlib
import zlib
from datetime import UTC, datetime
from pathlib import Path

import filetype

from app.analysis.base import FileIntelligence
from app.services.entropy_service import EntropyService


class MetadataService:
    """Service gathering granular technical file intelligence."""

    ARCHIVE_EXTENSIONS = {".zip", ".tar", ".gz", ".tgz", ".bz2", ".7z", ".rar", ".xz"}
    BINARY_EXTENSIONS = {
        ".elf", ".exe", ".dll", ".so", ".dylib", ".bin", ".out", ".apk",
        ".sys", ".drv", ".class", ".pyc", ".o", ".a"
    }
    TEXT_EXTENSIONS = {
        ".txt", ".c", ".cpp", ".h", ".py", ".java", ".js", ".html",
        ".php", ".sh", ".rb", ".go", ".rs", ".json", ".xml", ".yaml",
        ".yml", ".ini", ".conf", ".sql", ".asm", ".s"
    }

    @classmethod
    def collect_file_intelligence(
        cls, file_path: str, workspace_root: str | None = None
    ) -> FileIntelligence:
        """
        Inspects file on disk and extracts complete technical metadata.
        """
        path = Path(file_path).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Target file not found: {file_path}")

        stat = path.stat()
        file_size = stat.st_size
        filename = path.name
        extension = path.suffix.lower()

        # Compute relative path if workspace_root provided
        relative_path = path.name
        if workspace_root:
            try:
                relative_path = str(path.relative_to(Path(workspace_root).resolve()))
            except ValueError:
                relative_path = path.name

        # Read first bytes for magic bytes and MIME detection
        magic_bytes_hex = ""
        first_chunk = b""
        with open(path, "rb") as f:
            first_chunk = f.read(4096)
            magic_bytes_hex = first_chunk[:16].hex()

        # MIME Detection using filetype with fallback
        mime_type = "application/octet-stream"
        kind = filetype.guess(path)
        if kind:
            mime_type = kind.mime
        else:
            # Fallback signature checks
            if first_chunk.startswith(b"\x7fELF"):
                mime_type = "application/x-executable"
            elif first_chunk.startswith(b"MZ"):
                mime_type = "application/x-dosexec"
            elif first_chunk.startswith(b"%PDF"):
                mime_type = "application/pdf"
            elif first_chunk.startswith(b"\xd4\xc3\xb2\xa1") or first_chunk.startswith(b"\xa1\xb2\xc3\xd4"):
                mime_type = "application/vnd.tcpdump.pcap"
            elif first_chunk.startswith(b"\x0a\x0d\x0d\x0a"):
                mime_type = "application/x-pcapng"
            elif cls._is_plain_text(first_chunk):
                mime_type = "text/plain"

        # Check binary vs text
        is_text = mime_type.startswith("text/") or cls._is_plain_text(first_chunk)
        is_binary = not is_text
        is_archive = extension in cls.ARCHIVE_EXTENSIONS or mime_type in {
            "application/zip", "application/x-tar", "application/gzip", "application/x-7z-compressed"
        }

        # Hashes (SHA256, SHA1, MD5, CRC32) for integrity fingerprinting
        sha256_h = hashlib.sha256()
        sha1_h = hashlib.sha1()  # noqa: S324
        md5_h = hashlib.md5()  # noqa: S324
        crc = 0

        with open(path, "rb") as f:
            while chunk := f.read(65536):
                sha256_h.update(chunk)
                sha1_h.update(chunk)
                md5_h.update(chunk)
                crc = zlib.crc32(chunk, crc)

        sha256 = sha256_h.hexdigest()
        sha1 = sha1_h.hexdigest()
        md5 = md5_h.hexdigest()
        crc32 = f"{crc & 0xFFFFFFFF:08x}"

        # Entropy
        entropy = EntropyService.calculate_file_entropy(str(path))
        entropy_label = EntropyService.classify_entropy(entropy)

        # Encoding heuristic
        encoding = "binary"
        if is_text:
            encoding = cls._detect_encoding(first_chunk)

        # Permissions and Owner
        permissions = oct(stat.st_mode)[-4:]
        owner = str(stat.st_uid) if hasattr(stat, "st_uid") else "system"

        created_time = datetime.fromtimestamp(stat.st_ctime, tz=UTC)
        modified_time = datetime.fromtimestamp(stat.st_mtime, tz=UTC)

        return FileIntelligence(
            filename=filename,
            absolute_path=str(path),
            relative_path=relative_path,
            extension=extension,
            file_size=file_size,
            entropy=entropy,
            entropy_label=entropy_label,
            magic_bytes=magic_bytes_hex,
            mime_type=mime_type,
            encoding=encoding,
            permissions=permissions,
            owner=owner,
            created_time=created_time,
            modified_time=modified_time,
            sha256=sha256,
            sha1=sha1,
            md5=md5,
            crc32=crc32,
            is_text=is_text,
            is_binary=is_binary,
            is_archive=is_archive,
        )

    @staticmethod
    def _is_plain_text(data: bytes) -> bool:
        """Determines if a sample contains printable text or binary null bytes."""
        if not data:
            return True
        if b"\x00" in data:
            return False
        # If > 90% printable ASCII or whitespace
        printable = sum(1 for b in data if 32 <= b <= 126 or b in (9, 10, 13))
        return (printable / len(data)) > 0.85

    @staticmethod
    def _detect_encoding(data: bytes) -> str:
        """Basic text encoding detection."""
        try:
            data.decode("utf-8")
            return "utf-8"
        except UnicodeDecodeError:
            try:
                data.decode("latin-1")
                return "latin-1"
            except Exception:
                return "ascii"
