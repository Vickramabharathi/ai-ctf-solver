"""
============================================
Challenge File Schemas
============================================
Request and response models for uploaded challenge files.
============================================
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ChallengeFileResponse(BaseModel):
    """Public representation of an uploaded challenge asset."""

    id: int
    challenge_id: int
    filename: str
    file_size: int
    mime_type: str
    sha256: str
    md5: str
    is_archive: bool
    is_extracted: bool
    extracted_path: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FileUploadSummary(BaseModel):
    """Summary of multiple files uploaded in a batch."""

    uploaded_files: list[ChallengeFileResponse]
    extracted_archives: int
    total_bytes_uploaded: int
