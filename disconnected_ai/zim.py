"""Extract article text from Kiwix / openZIM archives."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from libzim.reader import Archive

from disconnected_ai.html_text import html_to_text


@dataclass(frozen=True)
class ZimArticle:
    """One text article pulled from a ZIM file."""

    title: str
    path: str
    text: str
    mimetype: str


def open_archive(zim_path: str | Path) -> Archive:
    path = Path(zim_path)
    if not path.is_file():
        raise FileNotFoundError(f"ZIM file not found: {path}")
    return Archive(str(path))


def iter_articles(
    zim_path: str | Path,
    *,
    limit: int | None = None,
    min_chars: int = 80,
) -> Iterator[ZimArticle]:
    """Yield HTML articles from a ZIM as plain-text documents.

    Skips redirects and non-HTML entries. ``limit`` caps how many articles
    are returned (useful for backpack-sized smoke tests).
    """
    archive = open_archive(zim_path)
    emitted = 0

    for index in range(archive.all_entry_count):
        if limit is not None and emitted >= limit:
            break

        entry = archive.get_entry_by_id(index)
        if entry.is_redirect:
            continue

        try:
            item = entry.get_item()
        except RuntimeError:
            continue

        if "html" not in (item.mimetype or "").lower():
            continue

        title = (item.title or entry.title or item.path or "").strip()
        if not title or title.startswith("_"):
            continue

        raw = bytes(item.content).decode("utf-8", errors="ignore")
        text = html_to_text(raw)
        if len(text) < min_chars:
            continue

        yield ZimArticle(
            title=title,
            path=item.path,
            text=text,
            mimetype=item.mimetype,
        )
        emitted += 1


def archive_summary(zim_path: str | Path) -> dict:
    archive = open_archive(zim_path)
    return {
        "path": str(Path(zim_path).resolve()),
        "entry_count": archive.entry_count,
        "all_entry_count": archive.all_entry_count,
        "article_count": archive.article_count,
        "has_fulltext_index": archive.has_fulltext_index,
        "has_new_namespace_scheme": archive.has_new_namespace_scheme,
    }
