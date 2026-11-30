"""Paragraph-aware text chunking for RAG ingest."""

from __future__ import annotations


def chunk_text(text: str, max_words: int = 200) -> list[str]:
    """Split text into chunks that respect paragraph boundaries.

    Accumulates paragraphs until adding the next one would exceed
    ``max_words``, then starts a new chunk. Oversized single paragraphs
    become their own chunk.
    """
    if max_words < 1:
        raise ValueError("max_words must be >= 1")

    paragraphs = text.split("\n\n")
    chunks: list[str] = []
    current: list[str] = []
    current_words = 0

    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        words = len(paragraph.split())
        if current and current_words + words > max_words:
            chunks.append("\n\n".join(current))
            current = [paragraph]
            current_words = words
        else:
            current.append(paragraph)
            current_words += words

    if current:
        chunks.append("\n\n".join(current))

    return chunks
