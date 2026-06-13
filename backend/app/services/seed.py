"""Seed sample documents on first run."""
import uuid

from app.config import SAMPLE_DIR
from app.db import database as db
from app.security.upload import hash_content
from app.services.processing import process_document


def seed_sample_documents() -> None:
    existing = db.list_documents()
    if existing:
        return

    sample_files = sorted(SAMPLE_DIR.glob("*"))
    if not sample_files:
        return

    for path in sample_files:
        if not path.is_file():
            continue
        data = path.read_bytes()
        mime = "application/pdf" if path.suffix.lower() == ".pdf" else "text/plain"
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".webp"}:
            mime = f"image/{path.suffix.lower().lstrip('.')}"
            if mime == "image/jpg":
                mime = "image/jpeg"
        doc_id = str(uuid.uuid4())
        db.create_document(doc_id, path.name, mime, hash_content(data))
        process_document(doc_id, path.name, data, mime)
