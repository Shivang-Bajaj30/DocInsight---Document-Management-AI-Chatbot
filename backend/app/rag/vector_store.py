import json
import pickle
from pathlib import Path
from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer

from app.config import DATA_DIR, get_settings

VECTOR_STORE_PATH = DATA_DIR / "vectors.pkl"

_embedder = None
_store: dict[str, Any] | None = None


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        settings = get_settings()
        _embedder = SentenceTransformer(settings.embedding_model)
    return _embedder


def _load_store() -> dict[str, Any]:
    global _store
    if _store is not None:
        return _store
    if VECTOR_STORE_PATH.exists():
        with open(VECTOR_STORE_PATH, "rb") as f:
            _store = pickle.load(f)
    else:
        _store = {"ids": [], "documents": [], "embeddings": None, "metadatas": []}
    return _store


def _save_store(store: dict[str, Any]) -> None:
    global _store
    VECTOR_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(VECTOR_STORE_PATH, "wb") as f:
        pickle.dump(store, f)
    _store = store


def _chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    if len(text) <= chunk_size:
        return [text] if text.strip() else []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return chunks


def index_document(doc_id: str, filename: str, pages: list[dict[str, Any]]) -> int:
    settings = get_settings()
    embedder = _get_embedder()
    store = _load_store()

    # Remove existing chunks for this document
    keep_indices = [i for i, m in enumerate(store["metadatas"]) if m.get("document_id") != doc_id]
    if keep_indices:
        store["ids"] = [store["ids"][i] for i in keep_indices]
        store["documents"] = [store["documents"][i] for i in keep_indices]
        store["metadatas"] = [store["metadatas"][i] for i in keep_indices]
        if store["embeddings"] is not None and len(keep_indices) > 0:
            store["embeddings"] = store["embeddings"][keep_indices]
        else:
            store["embeddings"] = None
    else:
        store = {"ids": [], "documents": [], "embeddings": None, "metadatas": []}

    new_ids: list[str] = []
    new_docs: list[str] = []
    new_meta: list[dict] = []

    for page in pages:
        page_num = page["page_number"]
        text = page["extracted_text"] or ""
        tables = json.loads(page.get("tables_json") or "[]")
        table_blob = ""
        if tables:
            table_blob = "\n".join(
                f"Table: {' | '.join(t.get('headers', []))} "
                + " ; ".join(" | ".join(r) for r in t.get("rows", []))
                for t in tables
            )
        full = f"{text}\n{table_blob}".strip()
        for i, chunk in enumerate(_chunk_text(full, settings.chunk_size, settings.chunk_overlap)):
            chunk_id = f"{doc_id}_p{page_num}_c{i}"
            new_ids.append(chunk_id)
            new_docs.append(chunk)
            new_meta.append(
                {
                    "document_id": doc_id,
                    "filename": filename,
                    "page_number": page_num,
                    "chunk_index": i,
                }
            )

    if not new_ids:
        _save_store(store)
        return 0

    new_embeddings = embedder.encode(new_docs, show_progress_bar=False)

    store["ids"].extend(new_ids)
    store["documents"].extend(new_docs)
    store["metadatas"].extend(new_meta)

    if store["embeddings"] is None or len(store["embeddings"]) == 0:
        store["embeddings"] = np.array(new_embeddings)
    else:
        store["embeddings"] = np.vstack([store["embeddings"], new_embeddings])

    _save_store(store)
    return len(new_ids)


def retrieve(query: str, top_k: int | None = None) -> list[dict[str, Any]]:
    settings = get_settings()
    store = _load_store()
    k = top_k or settings.rag_top_k

    if not store["ids"] or store["embeddings"] is None:
        return []

    embedder = _get_embedder()
    query_emb = embedder.encode([query], show_progress_bar=False)[0]

    embeddings = store["embeddings"]
    norms = np.linalg.norm(embeddings, axis=1) * np.linalg.norm(query_emb)
    norms = np.where(norms == 0, 1e-10, norms)
    scores = np.dot(embeddings, query_emb) / norms

    top_indices = np.argsort(scores)[::-1][:k]

    chunks = []
    for idx in top_indices:
        meta = store["metadatas"][idx]
        chunks.append(
            {
                "chunk_id": store["ids"][idx],
                "text": store["documents"][idx],
                "document_id": meta["document_id"],
                "filename": meta["filename"],
                "page_number": int(meta["page_number"]),
                "score": float(scores[idx]),
            }
        )
    return chunks
