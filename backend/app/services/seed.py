"""Seed sample documents on first run."""
import uuid
import threading
import time

from app.config import SAMPLE_DIR
from app.db import database as db
from app.security.upload import hash_content
from app.services.processing import process_document


def _seed_worker() -> None:
    # Small initial delay to let server bind to port and stabilize
    time.sleep(5.0)
    
    try:
        existing = db.list_documents()
        if existing:
            return

        sample_files = sorted(SAMPLE_DIR.glob("*"))
        if not sample_files:
            return

        for path in sample_files:
            if not path.is_file():
                continue
            data = path.read_bytes()
            mime = "application/pdf" if path.suffix.lower() == ".pdf" else "text/plain"
            if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".webp"}:
                mime = f"image/{path.suffix.lower().lstrip('.')}"
                if mime == "image/jpg":
                    mime = "image/jpeg"
            doc_id = str(uuid.uuid4())
            db.create_document(doc_id, path.name, mime, hash_content(data))
            
            try:
                # Process sequentially in this background worker thread
                process_document(doc_id, path.name, data, mime)
            except Exception as e:
                # Log error and continue to other sample files
                print(f"Error seeding sample document {path.name}: {e}")
            
            # Cooldown sleep to let PyTorch/OCR memory release and prevent RAM spikes
            time.sleep(3.0)
    except Exception as e:
        print(f"Failed to complete seed worker execution: {e}")


def seed_sample_documents() -> None:
    # Run the seeding task in a background daemon thread so startup is instant
    thread = threading.Thread(target=_seed_worker, name="docinsight-seeder", daemon=True)
    thread.start()

