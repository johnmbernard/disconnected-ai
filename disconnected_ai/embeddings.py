"""Ollama embedding helpers."""

from __future__ import annotations

from typing import Iterable, Sequence

import ollama


def embed_texts(
    texts: Sequence[str],
    *,
    model: str,
    host: str | None = None,
    batch_size: int = 32,
) -> list[list[float]]:
    """Embed a list of texts with an Ollama embedding model.

    Batches requests to keep memory bounded on portable hardware.
    """
    if not texts:
        return []

    client = ollama.Client(host=host) if host else ollama.Client()
    vectors: list[list[float]] = []

    for start in range(0, len(texts), batch_size):
        batch = list(texts[start : start + batch_size])
        response = client.embed(model=model, input=batch)
        embeddings = response.get("embeddings")
        if embeddings is None:
            raise RuntimeError(f"Ollama embed returned no embeddings for model={model}")
        vectors.extend(embeddings)

    if len(vectors) != len(texts):
        raise RuntimeError(
            f"Expected {len(texts)} embeddings, got {len(vectors)} from model={model}"
        )
    return vectors


def embed_query(
    text: str,
    *,
    model: str,
    host: str | None = None,
) -> list[float]:
    return embed_texts([text], model=model, host=host, batch_size=1)[0]


def batched(iterable: Iterable[str], size: int) -> Iterable[list[str]]:
    batch: list[str] = []
    for item in iterable:
        batch.append(item)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch
