import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json

from app.config import DB_PATH, get_settings


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                content_hash TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                status_message TEXT DEFAULT '',
                page_count INTEGER DEFAULT 0,
                classification_json TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS pages (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                page_number INTEGER NOT NULL,
                extracted_text TEXT NOT NULL,
                tables_json TEXT,
                image_path TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS chat_sessions (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS chat_messages (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                citations_json TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_pages_doc ON pages(document_id);
            CREATE INDEX IF NOT EXISTS idx_docs_status ON documents(status);
            """
        )


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def create_document(doc_id: str, filename: str, mime_type: str, content_hash: str) -> None:
    now = _utcnow()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO documents (id, filename, mime_type, content_hash, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'pending', ?, ?)
            """,
            (doc_id, filename, mime_type, content_hash, now, now),
        )


def update_document_status(doc_id: str, status: str, message: str = "", page_count: int | None = None) -> None:
    with get_connection() as conn:
        if page_count is not None:
            conn.execute(
                "UPDATE documents SET status=?, status_message=?, page_count=?, updated_at=? WHERE id=?",
                (status, message, page_count, _utcnow(), doc_id),
            )
        else:
            conn.execute(
                "UPDATE documents SET status=?, status_message=?, updated_at=? WHERE id=?",
                (status, message, _utcnow(), doc_id),
            )


def save_classification(doc_id: str, classification: dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE documents SET classification_json=?, updated_at=? WHERE id=?",
            (json.dumps(classification), _utcnow(), doc_id),
        )


def insert_page(page_id: str, doc_id: str, page_number: int, text: str, tables: list, image_path: str) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO pages (id, document_id, page_number, extracted_text, tables_json, image_path)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (page_id, doc_id, page_number, text, json.dumps(tables), image_path),
        )


def get_document(doc_id: str) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
        return dict(row) if row else None


def list_documents() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM documents ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def get_page(doc_id: str, page_number: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM pages WHERE document_id=? AND page_number=?",
            (doc_id, page_number),
        ).fetchone()
        return dict(row) if row else None


def get_pages_for_document(doc_id: str) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM pages WHERE document_id=? ORDER BY page_number",
            (doc_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def create_chat_session(session_id: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_sessions (id, created_at) VALUES (?, ?)",
            (session_id, _utcnow()),
        )


def save_chat_message(msg_id: str, session_id: str, role: str, content: str, citations: list | None = None) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO chat_messages (id, session_id, role, content, citations_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (msg_id, session_id, role, content, json.dumps(citations or []), _utcnow()),
        )


def get_chat_messages(session_id: str) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM chat_messages WHERE session_id=? ORDER BY created_at",
            (session_id,),
        ).fetchall()
        return [dict(r) for r in rows]
