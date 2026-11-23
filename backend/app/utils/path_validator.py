"""
============================================
Path Validator & Zip Slip Prevention Utility
============================================
Validates that file paths and extracted archive members remain strictly
confined within their designated base directory.
Defends against Zip Slip and Directory Traversal attacks (CWE-22).
============================================
"""

from pathlib import Path

from app.core.exceptions import BadRequestError


def is_safe_path(base_dir: str | Path, target_path: str | Path) -> bool:
    """
    Checks if target_path resolves strictly inside base_dir.
    """
    base = Path(base_dir).resolve()
    target = Path(target_path).resolve()
    try:
        target.relative_to(base)
        return True
    except ValueError:
        return False


def validate_safe_path(base_dir: str | Path, target_path: str | Path) -> Path:
    """
    Validates that target_path is within base_dir.
    Returns the resolved safe Path.

    Raises:
        BadRequestError: If path attempts directory traversal (Zip Slip).
    """
    base = Path(base_dir).resolve()
    target = Path(target_path).resolve()
    try:
        target.relative_to(base)
        return target
    except ValueError as exc:
        raise BadRequestError(
            message="Security violation: Path traversal or Zip Slip detected",
            details={
                "base_dir": str(base),
                "attempted_path": str(target_path),
            },
        ) from exc
