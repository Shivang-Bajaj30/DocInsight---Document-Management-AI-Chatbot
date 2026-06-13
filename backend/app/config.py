from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
PAGES_DIR = DATA_DIR / "pages"
SAMPLE_DIR = BASE_DIR / "sample_documents"
DB_PATH = DATA_DIR / "metadata.db"
CHROMA_DIR = DATA_DIR / "chroma"
VECTORS_PATH = DATA_DIR / "vectors.pkl"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    groq_api_key: str = ""
    api_secret_key: str = "dev-secret-change-in-production"
    storage_encryption_key: str = ""
    cors_origins: str = "http://localhost:3000"
    max_upload_size_mb: int = 50
    max_files_per_batch: int = 20
    tesseract_cmd: str | None = None
    poppler_path: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    embedding_model: str = "all-MiniLM-L6-v2"
    chunk_size: int = 800
    chunk_overlap: int = 100
    rag_top_k: int = 6

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    for d in (DATA_DIR, UPLOADS_DIR, PAGES_DIR, CHROMA_DIR, SAMPLE_DIR):
        d.mkdir(parents=True, exist_ok=True)
    return settings
