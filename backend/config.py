import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = Path(os.getenv("POLICYPILOT_UPLOAD_DIR", str(DATA_DIR / "uploads")))
SAMPLES_DIR = DATA_DIR / "samples"
DB_PATH = Path(os.getenv("POLICYPILOT_DB_PATH", str(DATA_DIR / "policypilot.db")))

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_MB", "25")) * 1024 * 1024

ENV_OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
ENV_OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
ENV_OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
ENV_OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small").strip()

# Runtime API key holder (never returned in plaintext or stored in frontend localStorage)
_runtime_api_key: str = ENV_OPENAI_API_KEY


def get_effective_api_key() -> str:
    return _runtime_api_key


def set_runtime_api_key(key: str) -> None:
    global _runtime_api_key
    _runtime_api_key = key.strip()


def mask_api_key(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 8:
        return "****"
    return f"{key[:4]}...{key[-4:]}"

