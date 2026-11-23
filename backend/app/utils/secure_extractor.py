"""
============================================
Secure Archive Extractor Utility
============================================
Extracts ZIP, TAR, GZ, and 7z archives with strict security controls:
1. Prevents Zip Slip attacks by verifying destination canonical containment
2. Enforces maximum decompression size limits (prevents Zip Bombs)
3. Enforces maximum file count limits
4. Maintains directory structure safely
============================================
"""

import gzip
import os
import shutil
import tarfile
import zipfile
from pathlib import Path

import py7zr

from app.core.config import settings
from app.core.exceptions import BadRequestError
from app.core.logging import get_logger
from app.utils.path_validator import validate_safe_path

logger = get_logger(__name__)


class SecureExtractor:
    """
    Safely unpacks archives while enforcing Zip Slip and Zip Bomb protections.
    """

    def __init__(
        self,
        max_total_size: int | None = None,
        max_file_count: int | None = None,
    ):
        self.max_total_size = max_total_size or settings.MAX_EXTRACTION_SIZE_BYTES
        self.max_file_count = max_file_count or settings.MAX_EXTRACTION_FILES_COUNT

    def extract_archive(
        self,
        archive_path: Path,
        destination_dir: Path,
    ) -> list[str]:
        """
        Detects archive type and extracts safely into destination_dir.

        Returns:
            list[str]: Relative paths of all successfully extracted files.
        """
        destination_dir.mkdir(parents=True, exist_ok=True)
        archive_name = archive_path.name.lower()

        if zipfile.is_zipfile(archive_path):
            return self._extract_zip(archive_path, destination_dir)
        elif tarfile.is_tarfile(archive_path):
            return self._extract_tar(archive_path, destination_dir)
        elif archive_name.endswith(".gz") and not archive_name.endswith(".tar.gz"):
            return self._extract_gzip(archive_path, destination_dir)
        elif py7zr.is_7zfile(archive_path):
            return self._extract_7z(archive_path, destination_dir)
        else:
            raise BadRequestError(
                f"Unsupported or corrupted archive format: {archive_path.name}"
            )

    def _extract_zip(self, archive_path: Path, dest_dir: Path) -> list[str]:
        extracted_files: list[str] = []
        total_size = 0
        file_count = 0

        with zipfile.ZipFile(archive_path, "r") as zf:
            for member in zf.infolist():
                file_count += 1
                if file_count > self.max_file_count:
                    raise BadRequestError("Decompression bomb protection: Archive contains too many files")

                total_size += member.file_size
                if total_size > self.max_total_size:
                    raise BadRequestError("Decompression bomb protection: Uncompressed size exceeds maximum limit")

                # Validate safe destination path (prevents Zip Slip)
                target_path = validate_safe_path(dest_dir, dest_dir / member.filename)

                if member.is_dir():
                    target_path.mkdir(parents=True, exist_ok=True)
                else:
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(member) as source, open(target_path, "wb") as target:
                        shutil.copyfileobj(source, target)
                    extracted_files.append(str(target_path.relative_to(dest_dir)))

        return extracted_files

    def _extract_tar(self, archive_path: Path, dest_dir: Path) -> list[str]:
        extracted_files: list[str] = []
        total_size = 0
        file_count = 0

        with tarfile.open(archive_path, "r:*") as tf:
            for member in tf.getmembers():
                file_count += 1
                if file_count > self.max_file_count:
                    raise BadRequestError("Decompression bomb protection: Archive contains too many files")

                total_size += member.size
                if total_size > self.max_total_size:
                    raise BadRequestError("Decompression bomb protection: Uncompressed size exceeds maximum limit")

                target_path = validate_safe_path(dest_dir, dest_dir / member.name)

                if member.isdir():
                    target_path.mkdir(parents=True, exist_ok=True)
                elif member.isreg():
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    fileobj = tf.extractfile(member)
                    if fileobj:
                        with open(target_path, "wb") as target:
                            shutil.copyfileobj(fileobj, target)
                        extracted_files.append(str(target_path.relative_to(dest_dir)))

        return extracted_files

    def _extract_gzip(self, archive_path: Path, dest_dir: Path) -> list[str]:
        # Single file GZIP (e.g. file.txt.gz -> file.txt)
        out_name = archive_path.stem
        target_path = validate_safe_path(dest_dir, dest_dir / out_name)

        with gzip.open(archive_path, "rb") as gz_in, open(target_path, "wb") as f_out:
            shutil.copyfileobj(gz_in, f_out)

        return [out_name]

    def _extract_7z(self, archive_path: Path, dest_dir: Path) -> list[str]:
        extracted_files: list[str] = []
        with py7zr.SevenZipFile(archive_path, mode="r") as z:
            all_names = z.getnames()
            if len(all_names) > self.max_file_count:
                raise BadRequestError("Decompression bomb protection: Archive contains too many files")

            for name in all_names:
                validate_safe_path(dest_dir, dest_dir / name)

            z.extractall(path=str(dest_dir))  # noqa: S202

            for root, _, files in os.walk(dest_dir):
                for f in files:
                    p = Path(root) / f
                    extracted_files.append(str(p.relative_to(dest_dir)))

        return extracted_files
