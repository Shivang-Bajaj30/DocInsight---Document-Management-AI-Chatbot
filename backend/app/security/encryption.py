import base64
import hashlib
import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings


def _derive_key(secret: str) -> bytes:
    digest = hashlib.sha256(secret.encode()).digest()
    return base64.urlsafe_b64encode(digest)


def get_fernet() -> Fernet:
    settings = get_settings()
    key = settings.storage_encryption_key.strip()
    if not key:
        return Fernet(_derive_key(settings.api_secret_key))
    try:
        return Fernet(key.encode() if isinstance(key, str) else key)
    except Exception:
        return Fernet(_derive_key(settings.api_secret_key))


def encrypt_bytes(data: bytes) -> bytes:
    return get_fernet().encrypt(data)


def decrypt_bytes(data: bytes) -> bytes:
    try:
        return get_fernet().decrypt(data)
    except InvalidToken as exc:
        raise ValueError("Unable to decrypt stored document") from exc


def encrypt_file(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    payload = src.read_bytes()
    dest.write_bytes(encrypt_bytes(payload))


def decrypt_file_to_bytes(path: Path) -> bytes:
    return decrypt_bytes(path.read_bytes())


def secure_filename(name: str) -> str:
    base = os.path.basename(name.replace("\\", "/"))
    safe = "".join(c for c in base if c.isalnum() or c in "._- ")
    return safe.strip()[:200] or "document"
