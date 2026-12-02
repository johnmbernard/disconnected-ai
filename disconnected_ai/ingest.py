"""Build a knowledge base from ZIM archives or plain-text documents."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import numpy as np

from disconnected_ai.chunking import chunk_text
from disconnected_ai.config import Settings
from disconnected_ai.embeddings import embed_texts
from disconnected_ai.store import ChunkRecord, KnowledgeStore
from disconnected_ai.zim import archive_summary, iter_articles


def _read_text_file(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def documents_from_paths(paths: Iterable[Path]) -> list[tuple[str, str, str, str]]:
    """Return (title, path, source, text) tuples for plain files."""
    docs: list[tuple[str, str, str, str]] = []
    for path in paths:
        path = Path(path)
        if path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.suffix.lower() in {".txt", ".md"} and child.is_file():
                    docs.append(
                        (
                            child.stem,
                            str(child),
                            "text",
                            _read_text_file(child),
                        )
                    )
        elif path.is_file():
            docs.append((path.stem, str(path), "text", _read_text_file(path)))
        else:
            raise FileNotFoundError(path)
    return docs


def build_chunks_from_docs(
    docs: list[tuple[str, str, str, str]],
    *,
    max_words: int,
) -> list[ChunkRecord]:
    records: list[ChunkRecord] = []
    for title, path, source, text in docs:
        pieces = chunk_text(text, max_words=max_words)
        for chunk_index, piece in enumerate(pieces):
            records.append(
                ChunkRecord(
                    id=len(records),
                    text=piece,
                    source=source,
                    title=title,
                    path=path,
                    chunk_index=chunk_index,
                )
            )
    return records


def extract_zim_documents(
    zim_path: str | Path,
    *,
    article_limit: int | None = None,
    min_chars: int = 80,
) -> list[tuple[str, str, str, str]]:
    """Map/normalize a ZIM into ``(title, path, source, text)`` documents."""
    zim_path = Path(zim_path)
    docs: list[tuple[str, str, str, str]] = []
    for article in iter_articles(
        zim_path, limit=article_limit, min_chars=min_chars
    ):
        docs.append((article.title, article.path, "zim", article.text))
    return docs


def ingest_zim(
    zim_path: str | Path,
    *,
    settings: Settings | None = None,
    article_limit: int | None = None,
    min_chars: int = 80,
    embed: bool = True,
) -> dict:
    """Extract, chunk, optionally embed, and index a Kiwix ZIM file.

    When ``embed`` is False, writes ``chunks.json`` + ``manifest.json`` only
    (map/normalize + chunk artifacts; no Ollama / FAISS required).
    """
    settings = settings or Settings()
    zim_path = Path(zim_path)

    docs = extract_zim_documents(
        zim_path, article_limit=article_limit, min_chars=min_chars
    )
    if not docs:
        raise RuntimeError(f"No articles extracted from {zim_path}")

    return _finalize_ingest(
        docs,
        settings=settings,
        embed=embed,
        manifest_extra={
            "source_type": "zim",
            "source_path": str(zim_path.resolve()),
            "article_limit": article_limit,
            "articles_ingested": len(docs),
            "zim": archive_summary(zim_path),
        },
    )


def ingest_text(
    paths: list[str | Path],
    *,
    settings: Settings | None = None,
    embed: bool = True,
) -> dict:
    """Chunk, optionally embed, and index plain-text / markdown documents."""
    settings = settings or Settings()
    docs = documents_from_paths(Path(p) for p in paths)
    if not docs:
        raise RuntimeError("No text documents found to ingest")

    return _finalize_ingest(
        docs,
        settings=settings,
        embed=embed,
        manifest_extra={
            "source_type": "text",
            "source_paths": [str(Path(p).resolve()) for p in paths],
            "documents_ingested": len(docs),
        },
    )


def _write_chunks_only(
    records: list[ChunkRecord],
    *,
    settings: Settings,
    manifest: dict,
) -> dict:
    """Persist chunk + manifest artifacts without embeddings (normalize stage)."""
    settings.knowledge_dir.mkdir(parents=True, exist_ok=True)
    payload = [asdict(record) for record in records]
    settings.metadata_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    manifest = {
        **manifest,
        "chunk_count": len(records),
        "embedded": False,
        "dimensions": None,
    }
    settings.manifest_path.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )
    return {
        "knowledge_dir": str(settings.knowledge_dir),
        "chunk_count": len(records),
        "dimensions": None,
        "embedded": False,
        "manifest": manifest,
    }


def _finalize_ingest(
    docs: list[tuple[str, str, str, str]],
    *,
    settings: Settings,
    manifest_extra: dict,
    embed: bool = True,
) -> dict:
    records = build_chunks_from_docs(docs, max_words=settings.chunk_max_words)
    if not records:
        raise RuntimeError("Chunking produced zero records")

    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "chunk_max_words": settings.chunk_max_words,
        **manifest_extra,
    }

    if not embed:
        summary = _write_chunks_only(records, settings=settings, manifest=manifest)
        print(json.dumps(summary, indent=2))
        return summary

    vectors = embed_texts(
        [record.text for record in records],
        model=settings.embed_model,
        host=settings.ollama_host,
    )
    array = np.asarray(vectors, dtype=np.float32)

    store = KnowledgeStore(settings)
    store.build(records, array)

    manifest["embedded"] = True
    store.save(manifest)

    summary = {
        "knowledge_dir": str(settings.knowledge_dir),
        "chunk_count": len(records),
        "dimensions": int(array.shape[1]),
        "embedded": True,
        "manifest": manifest,
    }
    print(json.dumps(summary, indent=2))
    return summary
