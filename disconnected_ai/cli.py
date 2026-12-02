"""Command-line interface for the Kiwix PoC."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from disconnected_ai import __version__
from disconnected_ai.config import DEFAULT_KNOWLEDGE_DIR, DEFAULT_SETTINGS, Settings
from disconnected_ai.ingest import ingest_text, ingest_zim
from disconnected_ai.query import ask
from disconnected_ai.zim import archive_summary


def _launch_app(args: argparse.Namespace, settings: Settings) -> int:
    from disconnected_ai.app import run_app

    run_app(
        host=args.host,
        port=args.port,
        settings=settings,
        open_browser=not args.no_browser,
    )
    return 0


def _settings_from_args(args: argparse.Namespace) -> Settings:
    settings = Settings(
        embed_model=args.embed_model,
        chat_model=args.chat_model,
        ollama_host=args.ollama_host,
        chunk_max_words=args.chunk_max_words,
        top_k=args.top_k,
        knowledge_dir=Path(args.knowledge_dir),
    )
    return settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="disconnected-ai",
        description=(
            "Disconnected AI — offline RAG for DDIL environments. "
            "Kiwix branch: ingest ZIM knowledge bases and query them locally."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument(
        "--knowledge-dir",
        default=str(DEFAULT_KNOWLEDGE_DIR),
        help="Directory for chunks.json / vectors.faiss / manifest.json",
    )
    shared.add_argument(
        "--embed-model",
        default=DEFAULT_SETTINGS.embed_model,
        help="Ollama embedding model",
    )
    shared.add_argument(
        "--chat-model",
        default=DEFAULT_SETTINGS.chat_model,
        help="Ollama chat model",
    )
    shared.add_argument(
        "--ollama-host",
        default=DEFAULT_SETTINGS.ollama_host,
        help="Ollama base URL",
    )
    shared.add_argument(
        "--chunk-max-words",
        type=int,
        default=DEFAULT_SETTINGS.chunk_max_words,
        help="Max words per chunk during ingest",
    )
    shared.add_argument(
        "--top-k",
        type=int,
        default=DEFAULT_SETTINGS.top_k,
        help="Number of chunks to retrieve at query time",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    zim_info = sub.add_parser(
        "zim-info",
        parents=[shared],
        help="Show metadata for a ZIM archive",
    )
    zim_info.add_argument("zim", help="Path to a .zim file")

    ingest = sub.add_parser(
        "ingest",
        parents=[shared],
        help="Build a FAISS knowledge base from a ZIM or text files",
    )
    source = ingest.add_mutually_exclusive_group(required=True)
    source.add_argument("--zim", help="Path to a Kiwix .zim archive")
    source.add_argument(
        "--text",
        nargs="+",
        help="One or more .txt/.md files or directories",
    )
    ingest.add_argument(
        "--article-limit",
        type=int,
        default=None,
        help="Only ingest the first N ZIM articles (for smoke tests)",
    )
    ingest.add_argument(
        "--no-embed",
        action="store_true",
        help="Write chunks.json + manifest only (skip Ollama/FAISS)",
    )

    ask_parser = sub.add_parser(
        "ask",
        parents=[shared],
        help="Ask a question against the knowledge base",
    )
    ask_parser.add_argument("question", nargs="?", help="Question to ask")
    ask_parser.add_argument(
        "--no-context",
        action="store_true",
        help="Hide retrieved chunks in the console output",
    )

    status = sub.add_parser(
        "status",
        parents=[shared],
        help="Show knowledge-base manifest if present",
    )

    app_parser = sub.add_parser(
        "app",
        parents=[shared],
        help="Launch the local Disconnected AI chat app",
    )
    app_parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Bind address for the local app (default: 127.0.0.1)",
    )
    app_parser.add_argument(
        "--port",
        type=int,
        default=7860,
        help="Port for the local app (default: 7860)",
    )
    app_parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open a browser window automatically",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    settings = _settings_from_args(args)

    if args.command == "zim-info":
        print(json.dumps(archive_summary(args.zim), indent=2))
        return 0

    if args.command == "status":
        path = settings.manifest_path
        if not path.is_file():
            print(f"No knowledge base at {settings.knowledge_dir}", file=sys.stderr)
            return 1
        print(path.read_text(encoding="utf-8"))
        return 0

    if args.command == "ingest":
        embed = not args.no_embed
        if args.zim:
            ingest_zim(
                args.zim,
                settings=settings,
                article_limit=args.article_limit,
                embed=embed,
            )
        else:
            ingest_text(args.text, settings=settings, embed=embed)
        return 0

    if args.command == "ask":
        question = args.question
        if not question:
            question = input("Ask a question: ").strip()
        if not question:
            print("No question provided.", file=sys.stderr)
            return 1
        ask(
            question,
            settings=settings,
            top_k=args.top_k,
            show_context=not args.no_context,
        )
        return 0

    if args.command == "app":
        return _launch_app(args, settings)

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
