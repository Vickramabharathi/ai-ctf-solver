"""
============================================
Archive Service
============================================
Handles automatic archive identification and secure extraction
using SecureExtractor with Zip Slip and Zip Bomb protections.
============================================
"""

from pathlib import Path

from app.core.logging import get_logger
from app.utils.mime_detector import is_archive_mime_or_ext
from app.utils.secure_extractor import SecureExtractor

logger = get_logger(__name__)


class ArchiveService:
    """Service detecting archives and orchestrating extraction."""

    def __init__(self):
        self.extractor = SecureExtractor()

    def is_archive(self, filename: str, mime_type: str) -> bool:
        """Checks if file is an unpackable archive format."""
        return is_archive_mime_or_ext(filename, mime_type)

    def extract(self, archive_file_path: Path, output_dir: Path) -> list[str]:
        """
        Securely unpacks archive into output_dir.
        Returns list of extracted relative file paths.
        """
        logger.info(
            "archive_extraction_started",
            archive=archive_file_path.name,
            destination=str(output_dir),
        )
        extracted = self.extractor.extract_archive(archive_file_path, output_dir)
        logger.info(
            "archive_extraction_complete",
            archive=archive_file_path.name,
            files_extracted_count=len(extracted),
        )
        return extracted
