import json
import uuid

from flask import Blueprint, jsonify, request

from app.db import database as db
from app.rag.agent import generate_answer, retrieve
from app.security.auth import require_api_key

bp = Blueprint("chat", __name__, url_prefix="/api/chat")


@bp.post("")
@require_api_key
def chat():
    body = request.get_json(silent=True) or {}
    message = (body.get("message") or "").strip()
    if not message or len(message) > 4000:
        return jsonify({"detail": "Message required (1-4000 chars)"}), 400

    session_id = body.get("session_id") or str(uuid.uuid4())
    if not body.get("session_id"):
        db.create_chat_session(session_id)

    user_msg_id = str(uuid.uuid4())
    db.save_chat_message(user_msg_id, session_id, "user", message)

    history_rows = db.get_chat_messages(session_id)
    history = [{"role": r["role"], "content": r["content"]} for r in history_rows[:-1]]

    chunks = retrieve(message)
    result = generate_answer(message, history, chunks)

    assistant_msg_id = str(uuid.uuid4())
    db.save_chat_message(
        assistant_msg_id,
        session_id,
        "assistant",
        result["answer"],
        result.get("citations"),
    )

    return jsonify(
        {
            "session_id": session_id,
            "answer": result["answer"],
            "citations": result.get("citations", []),
            "grounded": result.get("grounded", False),
        }
    )


@bp.get("/sessions/<session_id>/history")
@require_api_key
def get_history(session_id: str):
    rows = db.get_chat_messages(session_id)
    messages = []
    for r in rows:
        citations = json.loads(r["citations_json"]) if r.get("citations_json") else []
        messages.append(
            {
                "id": r["id"],
                "role": r["role"],
                "content": r["content"],
                "citations": citations,
                "created_at": r["created_at"],
            }
        )
    return jsonify({"session_id": session_id, "messages": messages})
