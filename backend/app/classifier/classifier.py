import json
from typing import Any

import httpx

from app.config import get_settings

CLASSIFICATION_SCHEMA = {
    "document_type": "invoice | contract | report | memo | form | medical | legal | financial | correspondence | other",
    "primary_topic": "short topic label",
    "secondary_topics": ["list of related topics"],
    "content_characteristics": {
        "has_tables": False,
        "has_handwriting": False,
        "is_scanned": False,
        "language": "en",
        "formality": "formal | informal | mixed",
    },
    "sensitivity_level": "public | internal | confidential | restricted",
    "sensitivity_rationale": "brief explanation",
    "summary": "2-3 sentence summary",
    "key_entities": ["people, orgs, dates, amounts mentioned"],
    "confidence": 0.0,
}


def classify_document(filename: str, combined_text: str, page_count: int) -> dict[str, Any]:
    settings = get_settings()
    sample = combined_text[:12000]

    if not settings.groq_api_key or settings.groq_api_key.startswith("your_"):
        return _heuristic_classification(filename, sample, page_count)

    prompt = f"""Analyze this document and return ONLY valid JSON matching this schema:
{json.dumps(CLASSIFICATION_SCHEMA, indent=2)}

Document filename: {filename}
Page count: {page_count}

Document excerpt:
{sample}

Rules:
- sensitivity_level must reflect actual content (PII, financial, medical, legal => higher sensitivity)
- confidence is 0.0 to 1.0
- Return ONLY the JSON object, no markdown."""

    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.groq_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.groq_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                    "response_format": {"type": "json_object"},
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            return _normalize_classification(parsed)
    except Exception:
        return _heuristic_classification(filename, sample, page_count)


def _heuristic_classification(filename: str, text: str, page_count: int) -> dict[str, Any]:
    lower = (filename + " " + text[:5000]).lower()
    doc_type = "other"
    for label, keys in [
        ("invoice", ["invoice", "bill to", "amount due"]),
        ("contract", ["agreement", "contract", "party of the"]),
        ("report", ["report", "findings", "analysis"]),
        ("medical", ["patient", "diagnosis", "prescription"]),
        ("financial", ["balance sheet", "revenue", "profit"]),
        ("legal", ["whereas", "jurisdiction", "plaintiff"]),
        ("memo", ["memo", "memorandum"]),
        ("form", ["form", "application", "please fill"]),
    ]:
        if any(k in lower for k in keys):
            doc_type = label
            break

    sensitivity = "internal"
    if any(k in lower for k in ["ssn", "social security", "confidential", "restricted", "patient id"]):
        sensitivity = "confidential"
    if any(k in lower for k in ["top secret", "classified", "hipaa"]):
        sensitivity = "restricted"

    return {
        "document_type": doc_type,
        "primary_topic": doc_type.replace("_", " ").title(),
        "secondary_topics": [],
        "content_characteristics": {
            "has_tables": "|" in text or "table" in lower,
            "has_handwriting": "handwritten" in lower,
            "is_scanned": len(text) < 200,
            "language": "en",
            "formality": "formal",
        },
        "sensitivity_level": sensitivity,
        "sensitivity_rationale": "Heuristic classification (no LLM API key configured)",
        "summary": text[:300].strip() + ("..." if len(text) > 300 else ""),
        "key_entities": [],
        "confidence": 0.55,
    }


def _normalize_classification(data: dict[str, Any]) -> dict[str, Any]:
    base = _heuristic_classification("", "", 1)
    base.update(data)
    if "content_characteristics" in data:
        base["content_characteristics"] = {**base["content_characteristics"], **data["content_characteristics"]}
    conf = base.get("confidence", 0.7)
    try:
        base["confidence"] = max(0.0, min(1.0, float(conf)))
    except (TypeError, ValueError):
        base["confidence"] = 0.7
    return base
