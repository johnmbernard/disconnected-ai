"""Sample knowledge used when a real FAISS index / Ollama node is unavailable.

Lets the browser console and published playground stay interactive for UI
and API testing without a backpack node. Corpus mirrors the Kiwix climate
PoC theme (plain encyclopedia-style chunks), not a live ZIM ingest.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from disconnected_ai.kb_status import (
    format_kb_summary,
    is_kb_meta_question,
    sample_snapshot,
)
from disconnected_ai.store import ChunkRecord, SearchHit


DEMO_CHUNKS: list[ChunkRecord] = [
    ChunkRecord(
        id=0,
        title="Kiwix offline encyclopedia",
        source="sample",
        path="sample/kiwix.txt",
        chunk_index=0,
        text=(
            "Kiwix is offline reader software for ZIM archives. "
            "A ZIM file packages compressed encyclopedia articles so they can "
            "be searched without an internet connection — useful in DDIL "
            "and field environments."
        ),
    ),
    ChunkRecord(
        id=1,
        title="ZIM climate snapshot",
        source="sample",
        path="sample/kiwix.txt",
        chunk_index=1,
        text=(
            "Disconnected AI's Kiwix PoC ingests a climate-themed ZIM into a "
            "local FAISS index under the kiwix data directory. Sample mode here "
            "is only a small stand-in encyclopedia excerpt for UI testing before "
            "that ingest exists."
        ),
    ),
    ChunkRecord(
        id=2,
        title="100-year flood",
        source="sample",
        path="sample/climate.txt",
        chunk_index=0,
        text=(
            "A 100-year flood is a flood event that has a 1% chance of being equaled "
            "or exceeded in any given year. The term describes probability, not a "
            "schedule — such floods can occur more than once in a century."
        ),
    ),
    ChunkRecord(
        id=3,
        title="100% renewable energy",
        source="sample",
        path="sample/climate.txt",
        chunk_index=1,
        text=(
            "100% renewable energy means electricity and other energy services are "
            "supplied entirely from renewable sources such as wind, solar, hydro, "
            "and geothermal, without fossil fuels for that energy mix."
        ),
    ),
    ChunkRecord(
        id=4,
        title="1808 mystery eruption",
        source="sample",
        path="sample/climate.txt",
        chunk_index=2,
        text=(
            "The 1808 mystery eruption refers to a large volcanic eruption inferred "
            "from ice-core sulfate and historical haze reports. Its exact volcano "
            "remains uncertain; candidates have been proposed in the southwest Pacific."
        ),
    ),
    ChunkRecord(
        id=5,
        title="Greenhouse effect",
        source="sample",
        path="sample/climate.txt",
        chunk_index=3,
        text=(
            "The greenhouse effect is the warming of a planet's surface caused by "
            "atmospheric gases that trap outgoing infrared radiation. Water vapor, "
            "carbon dioxide, and methane are major greenhouse gases on Earth."
        ),
    ),
    ChunkRecord(
        id=6,
        title="Albedo",
        source="sample",
        path="sample/climate.txt",
        chunk_index=4,
        text=(
            "Albedo is the fraction of incoming sunlight reflected by a surface. "
            "Fresh snow has high albedo; dark ocean water has low albedo. Changes "
            "in ice cover therefore affect Earth's energy balance."
        ),
    ),
]


_TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass
class DemoAnswer:
    question: str
    answer: str
    hits: list[SearchHit]
    mode: str = "sample"


def _tokens(text: str) -> set[str]:
    return {token for token in _TOKEN_RE.findall(text.lower()) if len(token) > 2}


def retrieve_demo(question: str, *, top_k: int = 3) -> list[SearchHit]:
    query_tokens = _tokens(question)
    if not query_tokens:
        return [
            SearchHit(score=0.1, record=DEMO_CHUNKS[0]),
        ][:top_k]

    scored: list[SearchHit] = []
    for record in DEMO_CHUNKS:
        haystack = _tokens(f"{record.title} {record.text}")
        overlap = len(query_tokens & haystack)
        if overlap == 0:
            continue
        score = overlap / max(len(query_tokens), 1)
        scored.append(SearchHit(score=float(score), record=record))

    scored.sort(key=lambda hit: hit.score, reverse=True)
    if not scored:
        return [SearchHit(score=0.05, record=DEMO_CHUNKS[0])][:top_k]
    return scored[:top_k]


def answer_demo(question: str, *, top_k: int = 3) -> DemoAnswer:
    if is_kb_meta_question(question):
        summary = format_kb_summary(sample_snapshot(chunks=DEMO_CHUNKS))
        return DemoAnswer(question=question, answer=summary, hits=[])

    hits = retrieve_demo(question, top_k=top_k)
    if not hits or hits[0].score < 0.15:
        answer = (
            "I don't know based on the provided knowledge. "
            "(Sample mode — ingest a real knowledge base and connect Ollama for full RAG.)"
        )
    else:
        excerpts = " ".join(hit.record.text for hit in hits[:2])
        titles = ", ".join(
            hit.record.title for hit in hits[:2] if hit.record.title
        )
        answer = (
            f"{excerpts}\n\n"
            f"— Sample knowledge ({titles}). "
            "Connect a local node with Ollama + FAISS for live retrieval."
        )
    return DemoAnswer(question=question, answer=answer, hits=hits)
