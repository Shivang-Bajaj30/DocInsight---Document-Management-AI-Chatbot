import json
import uuid

from flask import Blueprint, jsonify, request, send_file
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge

from app.config import get_settings
from app.db import database as db
from app.security.auth import require_api_key
from app.security.upload import hash_content, read_and_validate_upload
from app.services.tasks import process_document_in_background

bp = Blueprint("documents", __name__, url_prefix="/api/documents")


def _doc_to_dict(d: dict) -> dict:
    classification = None
    if d.get("classification_json"):
        classification = json.loads(d["classification_json"])
    return {
        "id": d["id"],
        "filename": d["filename"],
        "status": d["status"],
        "status_message": d.get("status_message") or "",
        "page_count": d.get("page_count") or 0,
        "classification": classification,
        "mime_type": d["mime_type"],
    }


def _find_by_hash(content_hash: str) -> str | None:
    with db.get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM documents WHERE content_hash=? AND status='indexed' LIMIT 1",
            (content_hash,),
        ).fetchone()
        return row["id"] if row else None


def _valid_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
        return True
    except ValueError:
        return False


@bp.get("")
@require_api_key
def list_documents():
    return jsonify([_doc_to_dict(d) for d in db.list_documents()])


@bp.get("/<doc_id>")
@require_api_key
def get_document(doc_id: str):
    if not _valid_uuid(doc_id):
        return jsonify({"detail": "Invalid document ID"}), 400
    doc = db.get_document(doc_id)
    if not doc:
        return jsonify({"detail": "Document not found"}), 404
    return jsonify(_doc_to_dict(doc))


@bp.post("/upload")
@require_api_key
def upload_documents():
    settings = get_settings()
    files = request.files.getlist("files")
    if not files:
        return jsonify({"detail": "No files provided"}), 400
    if len(files) > settings.max_files_per_batch:
        return jsonify({"detail": f"Max {settings.max_files_per_batch} files per batch"}), 400

    queued = []
    for file in files:
        if not file.filename:
            continue
        try:
            filename, data, mime = read_and_validate_upload(file)
        except BadRequest as e:
            return jsonify({"detail": str(e.description)}), 400
        except RequestEntityTooLarge as e:
            return jsonify({"detail": str(e.description)}), 413

        content_hash = hash_content(data)
        doc_id = str(uuid.uuid4())

        existing = _find_by_hash(content_hash)
        if existing:
            queued.append({"id": existing, "filename": filename, "duplicate": True})
            continue

        db.create_document(doc_id, filename, mime, content_hash)
        process_document_in_background(doc_id, filename, data, mime)
        queued.append({"id": doc_id, "filename": filename, "duplicate": False})

    return jsonify({"queued": queued})
