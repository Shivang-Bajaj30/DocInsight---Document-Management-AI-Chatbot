import uuid

from app.config import PAGES_DIR, UPLOADS_DIR
from app.classifier.classifier import classify_document
from app.db import database as db
from app.parsers.document_parser import parse_document
from app.rag.agent import index_document
from app.security.encryption import decrypt_file_to_bytes, encrypt_bytes


def process_document(doc_id: str, filename: str, raw_data: bytes, mime: str) -> None:
    try:
        db.update_document_status(doc_id, "parsing", "Extracting text and page images")

        encrypted_path = UPLOADS_DIR / f"{doc_id}.enc"
        encrypted_path.write_bytes(encrypt_bytes(raw_data))

        parsed = parse_document(raw_data, mime, filename)

        combined_text = ""
        for page in parsed.pages:
            page_id = str(uuid.uuid4())
            image_rel = f"{doc_id}/page_{page.page_number}.png"
            image_path = PAGES_DIR / image_rel
            image_path.parent.mkdir(parents=True, exist_ok=True)
            image_path.write_bytes(page.image_bytes)

            db.insert_page(
                page_id=page_id,
                doc_id=doc_id,
                page_number=page.page_number,
                text=page.text,
                tables=page.tables,
                image_path=str(image_rel),
            )
            combined_text += page.text + "\n"

        db.update_document_status(doc_id, "classifying", "Running document classification", len(parsed.pages))

        classification = classify_document(filename, combined_text, len(parsed.pages))
        db.save_classification(doc_id, classification)

        db.update_document_status(doc_id, "indexing", "Building search index")

        pages_from_db = db.get_pages_for_document(doc_id)
        chunk_count = index_document(doc_id, filename, pages_from_db)

        db.update_document_status(
            doc_id,
            "indexed",
            f"Ready ({chunk_count} chunks indexed)",
            len(parsed.pages),
        )
    except Exception as exc:
        db.update_document_status(doc_id, "error", str(exc)[:500])


def load_document_bytes(doc_id: str) -> bytes:
    path = UPLOADS_DIR / f"{doc_id}.enc"
    if not path.exists():
        raise FileNotFoundError("Document not found")
    return decrypt_file_to_bytes(path)
