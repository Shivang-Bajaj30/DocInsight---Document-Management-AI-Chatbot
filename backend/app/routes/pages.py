from pathlib import Path

from flask import Blueprint, jsonify, send_file

from app.config import PAGES_DIR
from app.db import database as db
from app.security.auth import require_api_key

bp = Blueprint("pages", __name__, url_prefix="/api/pages")


def _is_safe_path(path: Path, base: Path) -> bool:
    try:
        path.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


@bp.get("/<doc_id>/<int:page_number>/image")
@require_api_key
def get_page_image(doc_id: str, page_number: int):
    page = db.get_page(doc_id, page_number)
    if not page:
        return jsonify({"detail": "Page not found"}), 404

    image_path = PAGES_DIR / page["image_path"]
    if not image_path.exists() or not _is_safe_path(image_path, PAGES_DIR):
        return jsonify({"detail": "Page image not found"}), 404

    return send_file(image_path, mimetype="image/png")


@bp.get("/<doc_id>/<int:page_number>")
@require_api_key
def get_page_details(doc_id: str, page_number: int):
    page = db.get_page(doc_id, page_number)
    if not page:
        return jsonify({"detail": "Page not found"}), 404

    import json
    tables = []
    if page.get("tables_json"):
        try:
            tables = json.loads(page["tables_json"])
        except Exception:
            pass

    return jsonify({
        "document_id": page["document_id"],
        "page_number": page["page_number"],
        "extracted_text": page["extracted_text"],
        "tables": tables
    })
