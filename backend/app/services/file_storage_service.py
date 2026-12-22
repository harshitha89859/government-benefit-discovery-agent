import os
import re
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, status

from app.core.config import Settings, get_settings

EXTENSION_MIME_MAP: dict[str, str] = {
    "pdf": "application/pdf",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
}


@dataclass
class ValidatedFile:
    extension: str
    mime_type: str
    file_size: int
    sanitized_filename: str
    content: bytes


def sanitize_filename(filename: str) -> str:
    """Strip directory components and unsafe characters from user-supplied filenames."""
    base = os.path.basename(filename or "document").strip()
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base)
    return cleaned[:200] or "document"


def detect_file_signature(content: bytes) -> str | None:
    """Inspect magic bytes to determine real file format rather than trusting MIME/extension."""
    if content.startswith(b"%PDF-"):
        return "pdf"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if content.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    return None


def validate_uploaded_file(
    *,
    filename: str,
    declared_mime_type: str | None,
    content: bytes,
    settings: Settings | None = None,
) -> ValidatedFile:
    """Validate extension, magic-byte file signature, MIME compatibility, and file size."""
    cfg = settings or get_settings()
    safe_name = sanitize_filename(filename)

    if "." not in safe_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must include a valid file extension (PDF, JPG, JPEG, or PNG).",
        )

    ext = safe_name.rsplit(".", 1)[-1].lower()
    allowed_exts = set(cfg.allowed_document_extensions_list)
    if ext not in allowed_exts or ext not in EXTENSION_MIME_MAP:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '.{ext}'. Allowed formats: {', '.join(sorted(allowed_exts))}.",
        )

    size = len(content)
    if size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if size > cfg.MAX_DOCUMENT_FILE_SIZE_BYTES:
        max_mb = round(cfg.MAX_DOCUMENT_FILE_SIZE_BYTES / (1024 * 1024), 2)
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File size exceeds the maximum allowed limit of {max_mb} MB.",
        )

    detected_kind = detect_file_signature(content)
    expected_kind = "jpeg" if ext in {"jpg", "jpeg"} else ext
    if detected_kind != expected_kind:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match its declared extension. Upload a valid PDF, JPG, or PNG file.",
        )

    canonical_mime = EXTENSION_MIME_MAP[ext]
    if declared_mime_type:
        declared = declared_mime_type.split(";")[0].strip().lower()
        valid_declared = {canonical_mime}
        if expected_kind == "jpeg":
            valid_declared.update({"image/jpg", "image/jpeg"})
        if declared and declared != "application/octet-stream" and declared not in valid_declared:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Declared MIME type does not match the uploaded file format.",
            )

    return ValidatedFile(
        extension=ext,
        mime_type=canonical_mime,
        file_size=size,
        sanitized_filename=safe_name,
        content=content,
    )


class FileStorageBackend(ABC):
    """Abstract storage interface allowing seamless migration to cloud object storage (S3/GCS)."""

    @abstractmethod
    def save_private_file(self, *, user_id: str, extension: str, content: bytes) -> str:
        """Persist file privately and return randomized storage_key."""

    @abstractmethod
    def read_private_file(self, storage_key: str) -> bytes:
        """Read private file bytes safely by storage_key."""

    @abstractmethod
    def delete_private_file(self, storage_key: str) -> None:
        """Delete private file safely if present."""


class LocalPrivateFileStorage(FileStorageBackend):
    """Private local filesystem storage outside any publicly served frontend directory."""

    def __init__(self, base_directory: str | None = None) -> None:
        cfg = get_settings()
        self.base_dir = Path(base_directory or cfg.DOCUMENT_STORAGE_DIR).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_safe_path(self, storage_key: str) -> Path:
        if not storage_key or ".." in storage_key or storage_key.startswith(("/", "\\")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid storage reference.",
            )
        candidate = (self.base_dir / storage_key).resolve()
        if candidate != self.base_dir and self.base_dir not in candidate.parents:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid storage path traversal attempt.",
            )
        return candidate

    def save_private_file(self, *, user_id: str, extension: str, content: bytes) -> str:
        safe_user_dir = re.sub(r"[^A-Za-z0-9_-]", "", str(user_id))
        random_name = f"{uuid.uuid4().hex}.{extension.lower().lstrip('.')}"
        storage_key = f"{safe_user_dir}/{random_name}"
        target_path = self._resolve_safe_path(storage_key)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(content)
        return storage_key

    def read_private_file(self, storage_key: str) -> bytes:
        target_path = self._resolve_safe_path(storage_key)
        if not target_path.is_file():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Stored document file could not be located.",
            )
        return target_path.read_bytes()

    def delete_private_file(self, storage_key: str) -> None:
        try:
            target_path = self._resolve_safe_path(storage_key)
            if target_path.is_file():
                target_path.unlink()
        except HTTPException:
            pass


def get_file_storage_service() -> FileStorageBackend:
    """Factory returning the configured private storage backend."""
    return LocalPrivateFileStorage()
