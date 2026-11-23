"""
============================================
Filename Sanitizer Utility
============================================
Sanitizes untrusted filenames submitted by users:
- Strips directory path components (prevents path traversal)
- Removes null bytes and control characters
- Replaces illegal/unsafe characters with underscores
- Truncates long filenames safely while preserving extension
============================================
"""

import os
import re
import unicodedata


def sanitize_filename(filename: str, max_length: int = 150) -> str:
    """
    Produces a safe, sanitized filename from untrusted user input.

    Args:
        filename: Raw untrusted filename string
        max_length: Maximum allowed length for the sanitized name

    Returns:
        Sanitized safe filename
    """
    if not filename:
        return "unnamed_file.bin"

    # Normalize unicode to NFKD
    cleaned = unicodedata.normalize("NFKD", filename)

    # Strip any directory components (e.g. ../ or ..\ or absolute paths)
    cleaned = os.path.basename(cleaned.replace("\\", "/"))

    # Remove null bytes and control characters
    cleaned = "".join(c for c in cleaned if c.isprintable() and c not in "\x00\r\n\t")

    # Replace problematic OS characters: < > : " / \ | ? *
    cleaned = re.sub(r'[<>:"/\\|?*]', "_", cleaned)

    # Strip leading/trailing spaces and dots (avoids hidden files / windows dot issues)
    cleaned = cleaned.strip(". ")

    if not cleaned:
        cleaned = "unnamed_file.bin"

    # Preserve file extension when truncating
    if len(cleaned) > max_length:
        name_part, ext = os.path.splitext(cleaned)
        allowed_name_len = max_length - len(ext)
        if allowed_name_len > 0:
            cleaned = name_part[:allowed_name_len] + ext
        else:
            cleaned = cleaned[:max_length]

    return cleaned
