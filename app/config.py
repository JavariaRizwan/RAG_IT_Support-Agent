
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data"
CHROMA_DIR = Path(os.getenv("CHROMA_DIR", str(ROOT / "chroma_db")))

# Google Gemini API Configuration
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")

CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite")
EMBEDDING_MODEL = os.getenv(
    "GEMINI_EMBEDDING_MODEL",
    "gemini-embedding-001"
)

COLLECTION_NAME = "it_support_knowledge"

# Chunk settings compared in the evaluation: name -> (chunk_size, chunk_overlap)
CHUNK_CONFIGS = {"A": (300, 50), "B": (600, 100), "C": (1000, 150)}


def get_active_config() -> str:
    """Chunk setting used by the API and retrieval (set CHUNK_CONFIG=A|B|C in .env; default B)."""
    cfg = os.getenv("CHUNK_CONFIG", "B").upper()
    if cfg not in CHUNK_CONFIGS:
        raise ValueError("CHUNK_CONFIG must be A, B or C")
    return cfg
