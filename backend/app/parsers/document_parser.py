import io
import json
from pathlib import Path

import fitz
import pdfplumber
import pytesseract
from PIL import Image, ImageDraw, ImageFont

from app.config import get_settings
from app.parsers.base import ParsedDocument, ParsedPage


def _configure_tesseract() -> None:
    settings = get_settings()
    if settings.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd


def _ocr_image(img: Image.Image) -> str:
    _configure_tesseract()
    return pytesseract.image_to_string(img, lang="eng").strip()


def _extract_tables(page) -> list[dict]:
    tables = []
    try:
        raw = page.extract_tables() or []
        for idx, table in enumerate(raw):
            if not table:
                continue
            headers = [str(c or "") for c in table[0]]
            rows = [[str(c or "") for c in row] for row in table[1:]]
            tables.append({"table_index": idx, "headers": headers, "rows": rows})
    except Exception:
        pass
    return tables


def _page_needs_ocr(text: str, has_images: bool) -> bool:
    cleaned = (text or "").strip()
    if len(cleaned) < 30 and has_images:
        return True
    if len(cleaned) < 10:
        return True
    return False


def _render_page_image(img: Image.Image, page_num: int) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _text_to_image(text: str, title: str = "") -> bytes:
    lines = (title + "\n\n" + text).split("\n")[:80]
    width, height = 850, max(1100, 40 * len(lines) + 80)
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    y = 40
    for line in lines:
        draw.text((40, y), line[:120], fill="black")
        y += 28
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _tables_to_text(tables: list[dict]) -> str:
    parts = []
    for t in tables:
        parts.append(f"[Table {t['table_index'] + 1}]")
        parts.append(" | ".join(t["headers"]))
        for row in t["rows"]:
            parts.append(" | ".join(row))
    return "\n".join(parts)


def parse_pdf(data: bytes) -> ParsedDocument:
    pages: list[ParsedPage] = []

    with fitz.open(stream=data, filetype="pdf") as fitz_doc:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for i, pdf_page in enumerate(pdf.pages):
                page_num = i + 1
                text = pdf_page.extract_text() or ""
                tables = _extract_tables(pdf_page)
                table_text = _tables_to_text(tables)
                if table_text:
                    text = f"{text}\n\n{table_text}".strip()

                # Render page image using PyMuPDF (no Poppler needed)
                try:
                    fitz_page = fitz_doc[i]
                    pix = fitz_page.get_pixmap(dpi=150)
                    image_bytes = pix.tobytes("png")
                    img = Image.open(io.BytesIO(image_bytes))
                except Exception:
                    img = Image.new("RGB", (850, 1100), "white")
                    image_bytes = _render_page_image(img, page_num)

                has_images = bool(getattr(pdf_page, "images", None))
                scanned = _page_needs_ocr(text, has_images)

                if scanned:
                    ocr_text = _ocr_image(img)
                    if len(ocr_text) > len(text):
                        text = ocr_text

                pages.append(
                    ParsedPage(
                        page_number=page_num,
                        text=text.strip(),
                        tables=tables,
                        image_bytes=image_bytes,
                        is_scanned=scanned,
                    )
                )

    if not pages:
        pages.append(
            ParsedPage(
                page_number=1,
                text="",
                image_bytes=_text_to_image("Empty PDF"),
                is_scanned=True,
            )
        )

    return ParsedDocument(pages=pages, source_type="pdf")


def parse_text(data: bytes, filename: str) -> ParsedDocument:
    text = data.decode("utf-8", errors="replace")
    chunks = _chunk_text(text, 3000)
    pages = []
    for idx, chunk in enumerate(chunks, start=1):
        pages.append(
            ParsedPage(
                page_number=idx,
                text=chunk,
                image_bytes=_text_to_image(chunk, title=filename),
            )
        )
    return ParsedDocument(pages=pages, source_type="text")


def parse_image(data: bytes) -> ParsedDocument:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    text = _ocr_image(img)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return ParsedDocument(
        pages=[
            ParsedPage(
                page_number=1,
                text=text,
                image_bytes=buf.getvalue(),
                is_scanned=True,
            )
        ],
        source_type="image",
    )


def _chunk_text(text: str, size: int) -> list[str]:
    if len(text) <= size:
        return [text]
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + size])
        start += size
    return chunks


def parse_document(data: bytes, mime: str, filename: str) -> ParsedDocument:
    if mime == "application/pdf" or filename.lower().endswith(".pdf"):
        return parse_pdf(data)
    if mime.startswith("image/"):
        return parse_image(data)
    return parse_text(data, filename)
