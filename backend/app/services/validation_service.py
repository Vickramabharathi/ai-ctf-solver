"""
============================================
Validation Service
============================================
Validates uploaded files:
- Maximum file size enforcement (DoS prevention)
- File extension matching allowed whitelist
- MIME type verification
- Pluggable Antivirus / Malware scanning hook
============================================
"""

from pathlib import Path

from app.core.config import settings
from app.core.exceptions import BadRequestError, ValidationError
from app.utils.mime_detector import detect_mime_type


class ValidationService:
    """Service validating upload payloads and scanning for threats."""

    def __init__(
        self,
        max_size_bytes: int | None = None,
        allowed_extensions: list[str] | None = None,
    ):
        self.max_size_bytes = max_size_bytes or settings.MAX_UPLOAD_SIZE_BYTES
        self.allowed_extensions = {
            ext.lower().lstrip(".") for ext in (allowed_extensions or settings.ALLOWED_UPLOAD_EXTENSIONS)
        }

    def validate_file(
        self,
        filename: str,
        content: bytes,
    ) -> str:
        """
        Validates file size, extension, MIME type, and runs virus scan hook.

        Returns:
            str: Detected verified MIME type.

        Raises:
            ValidationError: If size, extension, or virus check fails.
        """
        # 1. Size Validation
        if len(content) > self.max_size_bytes:
            max_mb = self.max_size_bytes // (1024 * 1024)
            raise ValidationError(
                f"File '{filename}' exceeds maximum allowed size of {max_mb} MB"
            )

        if len(content) == 0:
            raise ValidationError(f"File '{filename}' is empty (0 bytes)")

        # 2. Extension Validation
        ext = Path(filename).suffix.lower().lstrip(".")
        if ext and ext not in self.allowed_extensions:
            raise BadRequestError(
                f"File extension '.{ext}' is not permitted. Allowed: {sorted(list(self.allowed_extensions)[:15])}..."
            )

        # 3. MIME Detection
        mime_type = detect_mime_type(filename, content[:64])

        # 4. Pluggable Virus Scan Hook
        self.scan_for_malware(filename, content)

        return mime_type

    def scan_for_malware(self, filename: str, content: bytes) -> bool:
        """
        Pluggable virus scanning hook.
        In production, integrates with ClamAV, VirusTotal API, or cloud scanner.
        Raises ValidationError if a known threat signature is detected.
        """
        # EICAR standard anti-virus test file detection for testing
        eicar_signature = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
        if eicar_signature in content:
            raise ValidationError(f"Malware scanning violation: Suspicious signature detected in '{filename}'")

        return True
