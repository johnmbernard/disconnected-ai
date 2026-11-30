"""Runtime defaults for the Kiwix RAG PoC."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_KNOWLEDGE_DIR = ROOT / "knowledge" / "kiwix"
DEFAULT_DOCUMENTS_DIR = ROOT / "documents"
DEFAULT_ZIM_DIR = ROOT / "data" / "zim"


@dataclass
class Settings:
    """Model and retrieval settings used across ingest + query."""

    embed_model: str = "nomic-embed-text"
    chat_model: str = "qwen3:4b"
    ollama_host: str = "http://127.0.0.1:11434"
    chunk_max_words: int = 200
    top_k: int = 5
    knowledge_dir: Path = field(default_factory=lambda: DEFAULT_KNOWLEDGE_DIR)

    @property
    def metadata_path(self) -> Path:
        return self.knowledge_dir / "chunks.json"

    @property
    def faiss_path(self) -> Path:
        return self.knowledge_dir / "vectors.faiss"

    @property
    def manifest_path(self) -> Path:
        return self.knowledge_dir / "manifest.json"


DEFAULT_SETTINGS = Settings()
