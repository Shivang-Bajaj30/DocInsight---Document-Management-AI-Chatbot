import hashlib
from pathlib import Path

import magic
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge

from app.config import get_settings
from app.security.encryption import secure_filename

ALLOWED_MIME = {
    "application/pdf",
    "text/plain",
    "image/png",
    "image/jpeg",
    "image/tiff",
    "image/webp",
}

ALLOWED_EXT = {".pdf", ".txt", ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".webp"}


def _detect_mime(data: bytes) -> str:
    try:
        return magic.from_buffer(data, mime=True)
    except Exception:
        return "application/octet-stream"


def read_and_validate_upload(file_storage) -> tuple[str, bytes, str]:
    settings = get_settings()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024

    original_name = secure_filename(file_storage.filename or "document")
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXT:
        raise BadRequest(f"File type not allowed: {ext}")

    data = file_storage.read()
    if len(data) > max_bytes:
        raise RequestEntityTooLarge(f"File exceeds {settings.max_upload_size_mb}MB limit")
    if not data:
        raise BadRequest("Empty file")

    mime = _detect_mime(data)
    if mime not in ALLOWED_MIME:
        raise BadRequest(f"MIME type not allowed: {mime}")

    if ext == ".pdf" and mime != "application/pdf":
        raise BadRequest("File content does not match PDF extension")

    return original_name, data, mime


def hash_content(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
