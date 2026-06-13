import threading

from app.services.processing import process_document


def process_document_in_background(doc_id: str, filename: str, raw_data: bytes, mime: str) -> None:
    thread = threading.Thread(
        target=process_document,
        args=(doc_id, filename, raw_data, mime),
        daemon=True,
    )
    thread.start()
