"""Answer meta questions about the current knowledge base (not RAG chunks)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from disconnected_ai.config import Settings


_META_PATTERNS = [
    # "What is the current knowledge base?" / "what's your KB"
    re.compile(
        r"\b(what(?:'s|s| is)|describe|show|summarize|list|tell me about|tell me)\b.{0,40}\b"
        r"(?:your |the |this |our )?(?:current |active |loaded |ingested )?"
        r"(knowledge\s*base|kb|corpus|index)\b",
        re.IGNORECASE,
    ),
    # "current knowledge base" / "knowledge base currently"
    re.compile(
        r"\b(?:current |active |loaded |ingested )?(knowledge\s*base|kb|corpus)\b"
        r".{0,40}\b(status|summary|currently|current|loaded|ingested|contain|using|have|is)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(current|active|loaded|ingested)\s+(knowledge\s*base|kb|corpus)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bhow many (chunks|documents|articles|sources)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bwhat (mode|source|sources)\b.{0,40}\b(knowledge|running|using|are you)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(are you|you(?:'re| are)) (in )?(sample|live|demo) mode\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bknowledge\s*base\s+(status|summary|info|information)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(which|what)\s+(kb|corpus|zim|index)\b",
        re.IGNORECASE,
    ),
]


@dataclass
class KnowledgeSnapshot:
    """Structured view of whatever knowledge the node is answering from."""

    mode: str  # "sample" | "live"
    knowledge_dir: str
    chunk_count: int | None
    source_type: str | None
    source_paths: list[str]
    titles: list[str]
    ready: bool
    notes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "knowledge_dir": self.knowledge_dir,
            "chunk_count": self.chunk_count,
            "source_type": self.source_type,
            "source_paths": self.source_paths,
            "titles": self.titles,
            "ready": self.ready,
            "notes": self.notes,
        }


def is_kb_meta_question(question: str) -> bool:
    """True when the user is asking about KB status/summary, not content."""
    text = (question or "").strip()
    if not text:
        return False
    # Normalize curly quotes / extra punctuation noise from UI chips.
    normalized = (
        text.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    return any(pattern.search(normalized) for pattern in _META_PATTERNS)


def _unique_preserve(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.strip()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(key)
    return out


def _load_manifest(settings: Settings) -> dict[str, Any] | None:
    path = settings.manifest_path
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    return data if isinstance(data, dict) else None


def _load_chunk_titles(settings: Settings, *, limit: int = 12) -> list[str]:
    path = settings.metadata_path
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(raw, list):
        return []
    titles: list[str] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        if title:
            titles.append(title)
        if len(titles) >= limit * 3:
            break
    return _unique_preserve(titles)[:limit]


def _paths_from_manifest(manifest: dict[str, Any] | None) -> list[str]:
    if not manifest:
        return []
    paths: list[str] = []
    single = manifest.get("source_path")
    if isinstance(single, str) and single.strip():
        paths.append(single.strip())
    multi = manifest.get("source_paths")
    if isinstance(multi, list):
        for item in multi:
            if isinstance(item, str) and item.strip():
                paths.append(item.strip())
    return _unique_preserve(paths)


def sample_snapshot(
    *,
    knowledge_dir: str | Path | None = None,
    chunks: list[Any] | None = None,
) -> KnowledgeSnapshot:
    """Describe the built-in Kiwix/climate demo corpus."""
    # Local import keeps demo chunks as the single source of truth.
    from disconnected_ai.demo import DEMO_CHUNKS

    records = chunks if chunks is not None else DEMO_CHUNKS
    paths = _unique_preserve(
        [str(getattr(record, "path", "") or "") for record in records]
    )
    titles = _unique_preserve(
        [str(getattr(record, "title", "") or "") for record in records]
    )
    dir_label = str(knowledge_dir) if knowledge_dir is not None else "sample"
    return KnowledgeSnapshot(
        mode="sample",
        knowledge_dir=dir_label,
        chunk_count=len(records),
        source_type="sample",
        source_paths=paths,
        titles=titles,
        ready=True,
        notes=[
            "Sample mode uses a small Kiwix/climate-themed demo corpus "
            f"({len(records)} chunks), not an ingested Kiwix ZIM.",
            "Product default for live nodes is knowledge/kiwix after ZIM ingest "
            "with local Ollama + FAISS.",
        ],
    )


def live_snapshot(settings: Settings) -> KnowledgeSnapshot:
    """Describe the on-disk FAISS knowledge base from manifest + chunk metadata."""
    manifest = _load_manifest(settings)
    kb_ready = settings.metadata_path.is_file() and settings.faiss_path.is_file()
    chunk_count: int | None = None
    if manifest and isinstance(manifest.get("chunk_count"), int):
        chunk_count = manifest["chunk_count"]
    elif settings.metadata_path.is_file():
        try:
            raw = json.loads(settings.metadata_path.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                chunk_count = len(raw)
        except (json.JSONDecodeError, OSError):
            chunk_count = None

    source_type = None
    if manifest and isinstance(manifest.get("source_type"), str):
        source_type = manifest["source_type"]

    notes: list[str] = []
    if kb_ready:
        notes.append(
            "Live mode answers from the local FAISS index with Ollama embeddings/chat."
        )
    else:
        notes.append(
            f"Configured knowledge dir is {settings.knowledge_dir}, but no "
            "chunks.json / vectors.faiss were found yet."
        )

    return KnowledgeSnapshot(
        mode="live",
        knowledge_dir=str(settings.knowledge_dir),
        chunk_count=chunk_count,
        source_type=source_type,
        source_paths=_paths_from_manifest(manifest),
        titles=_load_chunk_titles(settings),
        ready=kb_ready,
        notes=notes,
    )


def format_kb_summary(snapshot: KnowledgeSnapshot) -> str:
    """Render a concise, honest status answer for chat UIs."""
    lines: list[str] = []
    if snapshot.mode == "sample":
        lines.append(
            "I'm currently in sample mode — not answering from an ingested "
            "Kiwix/FAISS knowledge base."
        )
    else:
        lines.append(
            "I'm currently in live mode with a local FAISS knowledge base."
        )

    lines.append("")
    lines.append(f"Knowledge directory: {snapshot.knowledge_dir}")
    if snapshot.chunk_count is not None:
        lines.append(f"Chunk count: {snapshot.chunk_count}")
    else:
        lines.append("Chunk count: unknown")
    if snapshot.source_type:
        lines.append(f"Source type: {snapshot.source_type}")
    if snapshot.source_paths:
        lines.append("Source paths:")
        for path in snapshot.source_paths[:8]:
            lines.append(f"  - {path}")
    if snapshot.titles:
        preview = ", ".join(snapshot.titles[:8])
        more = "" if len(snapshot.titles) <= 8 else f" (+{len(snapshot.titles) - 8} more)"
        lines.append(f"Titles: {preview}{more}")

    for note in snapshot.notes:
        lines.append("")
        lines.append(note)

    return "\n".join(lines).strip()
