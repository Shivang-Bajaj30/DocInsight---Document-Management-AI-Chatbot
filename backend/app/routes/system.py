from flask import Blueprint, jsonify

from app.config import get_settings
from app.db import database as db
from app.security.auth import require_api_key

bp = Blueprint("system", __name__, url_prefix="/api")


@bp.get("/health")
def health():
    settings = get_settings()
    docs = db.list_documents()
    return jsonify(
        {
            "status": "ok",
            "documents": len(docs),
            "indexed": sum(1 for d in docs if d["status"] == "indexed"),
            "llm_configured": bool(
                settings.groq_api_key and not settings.groq_api_key.startswith("your_")
            ),
        }
    )


@bp.get("/config/public")
@require_api_key
def public_config():
    settings = get_settings()
    return jsonify(
        {
            "max_upload_size_mb": settings.max_upload_size_mb,
            "max_files_per_batch": settings.max_files_per_batch,
        }
    )
