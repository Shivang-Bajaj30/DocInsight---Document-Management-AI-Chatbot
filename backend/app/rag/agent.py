import re
from typing import Any

import httpx

from app.config import get_settings
from app.rag.vector_store import index_document, retrieve as _retrieve

__all__ = ["index_document", "retrieve", "generate_answer"]


def retrieve(query: str, top_k: int | None = None) -> list[dict[str, Any]]:
    return _retrieve(query, top_k)


def _is_system_query(query: str) -> bool:
    q = query.lower()
    keywords = ["file", "document", "pdf", "txt", "source"]
    actions = ["show", "list", "what", "which", "view", "have", "index", "upload", "avail", "all", "reference"]
    
    has_action = any(a in q for a in actions)
    has_keyword = any(k in q for k in keywords)
    
    if q.strip() in {"files", "documents", "list", "show files", "list files", "show documents", "list documents"}:
        return True
        
    return has_action and has_keyword


def generate_answer(question: str, history: list[dict[str, str]], chunks: list[dict[str, Any]]) -> dict[str, Any]:
    settings = get_settings()

    from app.db import database as db
    all_docs = db.list_documents()
    indexed_docs = [d for d in all_docs if d["status"] == "indexed"]
    indexed_filenames = [d["filename"] for d in indexed_docs]
    
    is_sys = _is_system_query(question)
    max_score = max(c.get("score", 0) for c in chunks) if chunks else 0.0
    
    if not is_sys:
        if not chunks or max_score < 0.12:
            return {
                "answer": "I could not find relevant information in the uploaded documents to answer that question.",
                "citations": [],
                "grounded": False,
            }

    context_parts = []
    seen = set()
    citations = []
    for c in chunks:
        key = (c["document_id"], c["page_number"])
        if key not in seen:
            seen.add(key)
            citations.append(
                {
                    "document_id": c["document_id"],
                    "filename": c["filename"],
                    "page_number": c["page_number"],
                }
            )
        context_parts.append(f"[Source: {c['filename']} | Page {c['page_number']}]\n{c['text']}")

    context = "\n\n---\n\n".join(context_parts)
    history_text = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in history[-6:])

    indexed_files_str = ", ".join(indexed_filenames) if indexed_filenames else "None"

    system = f"""You are an intelligent document assistant for the DocInsight platform. Your job is to answer the user's questions using only the provided sources, or help them improve their queries.

Indexed Documents currently in the system: {indexed_files_str}

Follow these strict operational guidelines:
1. **Scope Restriction**: Only answer questions or discuss topics related to the uploaded documents or document Q&A. If the user's query is completely unrelated to the documents or document analysis (e.g. general programming, recipe instructions, general science, creative writing, or chit-chat), politely refuse to answer and redirect them back to the uploaded documents.
2. **System Queries (Files list)**: If the user asks about the available files, what files are uploaded, or lists of files, use the "Indexed Documents currently in the system" list above to answer them.
3. **Weak or Vague Queries**: If the retrieved sources are weak/empty or do not contain enough specific details to answer their question, but the question is clearly related to the documents (e.g. asking for revenue, contract terms, or summaries of documents), do not simply say you don't know. Instead, explain what is missing and suggest search/input improvements or terms they can use to find the information (e.g., "I couldn't find a direct answer. Try specifying the company name, a date range, or using search terms like 'Q3 revenue'").
4. **Accurate Answers with Citations**: If the sources contain the answer, answer it accurately and concisely. Always include inline citations in the format [filename, p.N] immediately after the claim or sentence that uses that source. Do not invent facts or extrapolate beyond the provided text.
5. **Be Conversational**: Keep your tone professional, helpful, and natural."""

    system_note = ""
    if max_score < 0.25 and not is_sys:
        system_note = "\n[System Note: The retrieval score for these sources is low, meaning the context below may be weak or incomplete. If the query is related to the documents, guide the user on how to refine their search or question. If it is completely unrelated to the documents, refuse it.]\n"

    user = f"""{system_note}
Conversation so far:
{history_text}

Sources:
{context}

Question: {question}

Answer:"""

    if not settings.groq_api_key or settings.groq_api_key.startswith("your_"):
        return _extractive_answer(question, chunks, citations)

    try:
        with httpx.Client(timeout=90.0) as client:
            resp = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.groq_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.groq_model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "temperature": 0.1,
                },
            )
            resp.raise_for_status()
            answer = resp.json()["choices"][0]["message"]["content"].strip()
            referred = [c for c in citations if c["filename"] in answer]
            return {"answer": answer, "citations": referred, "grounded": True}
    except Exception:
        return _extractive_answer(question, chunks, citations)


def _extractive_answer(question: str, chunks: list[dict[str, Any]], citations: list[dict]) -> dict[str, Any]:
    if _is_system_query(question):
        from app.db import database as db
        all_docs = db.list_documents()
        indexed_filenames = [d["filename"] for d in all_docs if d["status"] == "indexed"]
        files_str = "\n".join(f"- {f}" for f in indexed_filenames) if indexed_filenames else "No files indexed."
        return {
            "answer": f"Available indexed documents in the database:\n{files_str}",
            "citations": [],
            "grounded": True
        }

    q_words = set(re.findall(r"\w+", question.lower()))
    best = sorted(
        chunks,
        key=lambda c: sum(1 for w in q_words if w in c["text"].lower()),
        reverse=True,
    )[:3]

    parts = []
    for c in best:
        parts.append(f"From [{c['filename']}, p.{c['page_number']}]: {c['text'][:400]}...")
    answer = " ".join(parts) if parts else "I could not find relevant information in the uploaded documents."
    
    best_keys = {(c["document_id"], c["page_number"]) for c in best}
    referred = [c for c in citations if (c["document_id"], c["page_number"]) in best_keys]
    
    return {"answer": answer, "citations": referred, "grounded": bool(parts)}
