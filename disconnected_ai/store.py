"""Persist and search FAISS indexes plus chunk metadata."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from disconnected_ai.config import Settings


@dataclass
class ChunkRecord:
    """One retrievable knowledge chunk (embeddings live only in FAISS)."""

    id: int
    text: str
    source: str
    title: str = ""
    path: str = ""
    chunk_index: int = 0


@dataclass
class SearchHit:
    score: float
    record: ChunkRecord


class KnowledgeStore:
    """On-disk knowledge base: chunks.json + vectors.faiss + manifest.json."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.records: list[ChunkRecord] = []
        self.index: faiss.Index | None = None

    @property
    def knowledge_dir(self) -> Path:
        return self.settings.knowledge_dir

    def ensure_dir(self) -> None:
        self.knowledge_dir.mkdir(parents=True, exist_ok=True)

    def build(self, records: list[ChunkRecord], vectors: np.ndarray) -> None:
        if len(records) == 0:
            raise ValueError("Cannot build an empty knowledge store")
        if vectors.ndim != 2 or vectors.shape[0] != len(records):
            raise ValueError(
                f"Vector shape {vectors.shape} does not match {len(records)} records"
            )

        vectors = np.asarray(vectors, dtype=np.float32)
        faiss.normalize_L2(vectors)

        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)

        self.records = records
        self.index = index

    def save(self, manifest: dict[str, Any] | None = None) -> None:
        if self.index is None:
            raise RuntimeError("No index to save; call build() first")

        self.ensure_dir()
        payload = [asdict(record) for record in self.records]
        self.settings.metadata_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        faiss.write_index(self.index, str(self.settings.faiss_path))

        data = manifest or {}
        data.setdefault("chunk_count", len(self.records))
        data.setdefault("dimensions", int(self.index.d))
        data.setdefault("embed_model", self.settings.embed_model)
        data.setdefault("chat_model", self.settings.chat_model)
        self.settings.manifest_path.write_text(
            json.dumps(data, indent=2),
            encoding="utf-8",
        )

    def load(self) -> None:
        meta_path = self.settings.metadata_path
        faiss_path = self.settings.faiss_path
        if not meta_path.is_file() or not faiss_path.is_file():
            raise FileNotFoundError(
                f"Knowledge store not found under {self.knowledge_dir}. "
                "Run ingest first."
            )

        raw = json.loads(meta_path.read_text(encoding="utf-8"))
        self.records = [ChunkRecord(**item) for item in raw]
        self.index = faiss.read_index(str(faiss_path))

    def search(self, query_vector: list[float] | np.ndarray, top_k: int | None = None) -> list[SearchHit]:
        if self.index is None:
            raise RuntimeError("Index not loaded")

        k = top_k or self.settings.top_k
        k = min(k, len(self.records))
        vector = np.asarray([query_vector], dtype=np.float32)
        faiss.normalize_L2(vector)
        scores, ids = self.index.search(vector, k)

        hits: list[SearchHit] = []
        for score, record_id in zip(scores[0], ids[0]):
            if record_id < 0:
                continue
            hits.append(
                SearchHit(
                    score=float(score),
                    record=self.records[int(record_id)],
                )
            )
        return hits
