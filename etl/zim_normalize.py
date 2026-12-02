"""ZIM → map/normalize → chunked KB artifacts (v1 ETL job).

Wraps ``disconnected_ai.ingest.ingest_zim`` and writes under the shared
solution package layout (``package/LAYOUT.md``):

    <out>/
      etl-job.json
      kb/
        chunks.json
        manifest.json
        vectors.faiss   # when --embed
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from disconnected_ai.config import DEFAULT_SETTINGS, Settings
from disconnected_ai.ingest import ingest_zim

from etl.conventions import etl_job_path, kb_dir


JOB_NAME = "zim-normalize"
JOB_VERSION = "1"


def run_zim_normalize(
    zim_path: str | Path,
    out_dir: str | Path,
    *,
    article_limit: int | None = None,
    min_chars: int = 80,
    embed: bool = False,
    chunk_max_words: int | None = None,
    embed_model: str | None = None,
    ollama_host: str | None = None,
    solution_id: str = "general-knowledge",
) -> dict[str, Any]:
    """Run the ZIM normalize ETL job into a solution-root directory.

    Default is map/normalize + chunk only (no Ollama). Pass ``embed=True`` to
    also build FAISS vectors via the existing ingest path (local Ollama).
    """
    zim_path = Path(zim_path)
    out = Path(out_dir)
    if not zim_path.is_file():
        raise FileNotFoundError(f"ZIM file not found: {zim_path}")

    knowledge_dir = kb_dir(out)
    knowledge_dir.mkdir(parents=True, exist_ok=True)

    settings = Settings(
        knowledge_dir=knowledge_dir,
        chunk_max_words=chunk_max_words or DEFAULT_SETTINGS.chunk_max_words,
        embed_model=embed_model or DEFAULT_SETTINGS.embed_model,
        ollama_host=ollama_host or DEFAULT_SETTINGS.ollama_host,
    )

    started = datetime.now(timezone.utc)
    ingest_summary = ingest_zim(
        zim_path,
        settings=settings,
        article_limit=article_limit,
        min_chars=min_chars,
        embed=embed,
    )
    finished = datetime.now(timezone.utc)

    job: dict[str, Any] = {
        "job": JOB_NAME,
        "job_version": JOB_VERSION,
        "solution_id": solution_id,
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "zim": str(zim_path.resolve()),
        "out": str(out.resolve()),
        "kb_dir": str(knowledge_dir.resolve()),
        "embed": embed,
        "article_limit": article_limit,
        "status": "ok",
        "ingest": {
            "chunk_count": ingest_summary.get("chunk_count"),
            "dimensions": ingest_summary.get("dimensions"),
            "embedded": ingest_summary.get("embedded"),
            "knowledge_dir": ingest_summary.get("knowledge_dir"),
        },
    }
    etl_job_path(out).write_text(json.dumps(job, indent=2), encoding="utf-8")
    return job


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m etl zim-normalize",
        description=(
            "Normalize a Kiwix ZIM into chunked KB artifacts under a solution "
            "package root (local/offline; no GCP)."
        ),
    )
    parser.add_argument(
        "--zim",
        required=True,
        help="Path to a Kiwix .zim archive",
    )
    parser.add_argument(
        "--out",
        required=True,
        help="Solution package root; KB artifacts written to <out>/kb/",
    )
    parser.add_argument(
        "--solution-id",
        default="general-knowledge",
        help="Logical solution id recorded in etl-job.json",
    )
    parser.add_argument(
        "--article-limit",
        type=int,
        default=None,
        help="Only process the first N ZIM articles (smoke tests)",
    )
    parser.add_argument(
        "--min-chars",
        type=int,
        default=80,
        help="Skip articles shorter than this after HTML→text",
    )
    parser.add_argument(
        "--chunk-max-words",
        type=int,
        default=DEFAULT_SETTINGS.chunk_max_words,
        help="Max words per chunk",
    )
    parser.add_argument(
        "--embed",
        action="store_true",
        help="Also embed with local Ollama and write vectors.faiss",
    )
    parser.add_argument(
        "--embed-model",
        default=DEFAULT_SETTINGS.embed_model,
        help="Ollama embedding model (used only with --embed)",
    )
    parser.add_argument(
        "--ollama-host",
        default=DEFAULT_SETTINGS.ollama_host,
        help="Ollama base URL (used only with --embed)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        job = run_zim_normalize(
            args.zim,
            args.out,
            article_limit=args.article_limit,
            min_chars=args.min_chars,
            embed=args.embed,
            chunk_max_words=args.chunk_max_words,
            embed_model=args.embed_model,
            ollama_host=args.ollama_host,
            solution_id=args.solution_id,
        )
    except Exception as exc:  # noqa: BLE001 — CLI boundary
        print(json.dumps({"job": JOB_NAME, "status": "error", "error": str(exc)}, indent=2))
        print(str(exc), file=sys.stderr)
        return 1

    print(json.dumps(job, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
