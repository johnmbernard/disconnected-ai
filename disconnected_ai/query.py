"""Retrieve-and-generate over a local knowledge store."""

from __future__ import annotations

import re
from dataclasses import dataclass

import ollama

from disconnected_ai.config import Settings
from disconnected_ai.embeddings import embed_query
from disconnected_ai.kb_status import (
    format_kb_summary,
    is_kb_meta_question,
    live_snapshot,
)
from disconnected_ai.store import KnowledgeStore, SearchHit


SYSTEM_PROMPT = """You are Disconnected AI, an offline assistant for DDIL environments.
Answer using ONLY the provided KNOWLEDGE excerpts.
If the answer is not supported by KNOWLEDGE, say:
"I don't know based on the provided knowledge."
Be concise and cite article titles when helpful.
/no_think"""


_THINK_BLOCK_RE = re.compile(
    r"<think>.*?</think>\s*",
    re.IGNORECASE | re.DOTALL,
)
_THINK_CLOSE_RE = re.compile(r"</think>\s*", re.IGNORECASE)


def strip_thinking(text: str) -> str:
    """Remove leaked chain-of-thought blocks from model output.

    Some qwen3 builds emit only a closing think marker with the
    reasoning before it; take the text after the last marker in that case.
    """
    cleaned = _THINK_BLOCK_RE.sub("", text).strip()
    if "</think>" in cleaned.lower() or "<think>" in cleaned.lower():
        parts = _THINK_CLOSE_RE.split(cleaned)
        cleaned = parts[-1].strip()
    return cleaned or text.strip()


@dataclass
class Answer:
    question: str
    answer: str
    hits: list[SearchHit]


def build_prompt(question: str, hits: list[SearchHit]) -> str:
    blocks: list[str] = []
    for i, hit in enumerate(hits, start=1):
        title = hit.record.title or "untitled"
        source = hit.record.path or hit.record.source
        blocks.append(
            f"[{i}] {title} ({source})\n{hit.record.text}"
        )
    knowledge = "\n\n".join(blocks)
    return (
        f"KNOWLEDGE:\n{knowledge}\n\n"
        f"QUESTION:\n{question}"
    )


def ask(
    question: str,
    *,
    settings: Settings | None = None,
    top_k: int | None = None,
    show_context: bool = True,
) -> Answer:
    """Run RAG and optionally print results for the CLI."""
    result = answer_question(
        question,
        settings=settings,
        top_k=top_k,
    )

    if show_context:
        print("\nRetrieved knowledge:")
        for i, hit in enumerate(result.hits, start=1):
            print(f"\n--- Result {i} (score={hit.score:.4f}) ---")
            print(f"Title: {hit.record.title}")
            print(hit.record.text[:500] + ("..." if len(hit.record.text) > 500 else ""))

    print("\nAI response:\n")
    print(result.answer)
    return result


def answer_question(
    question: str,
    *,
    settings: Settings | None = None,
    top_k: int | None = None,
) -> Answer:
    """Quiet RAG call used by the app API and other non-CLI callers."""
    settings = settings or Settings()

    if is_kb_meta_question(question):
        summary = format_kb_summary(live_snapshot(settings))
        return Answer(question=question, answer=summary, hits=[])

    store = KnowledgeStore(settings)
    store.load()

    query_vector = embed_query(
        question,
        model=settings.embed_model,
        host=settings.ollama_host,
    )
    hits = store.search(query_vector, top_k=top_k or settings.top_k)

    client = ollama.Client(host=settings.ollama_host)
    response = client.chat(
        model=settings.chat_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_prompt(question, hits)},
        ],
        think=False,
    )
    raw = response["message"]["content"]
    content = strip_thinking(raw)
    return Answer(question=question, answer=content, hits=hits)
