"""CLI: python -m disconnected_ai_registry serve|publish|seed|list …"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from disconnected_ai_registry.service import RegistryService, seed_example
from disconnected_ai_registry.store import default_registry_root, get_store


def _repo_example() -> Path:
    # registry/ → repo root → package/examples/…
    here = Path(__file__).resolve()
    return here.parents[2] / "package" / "examples" / "general-knowledge-0.1.0"


def _cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn
    from fastapi import FastAPI

    from disconnected_ai_registry.api import attach_registry

    store = get_store(args.backend, root=Path(args.root) if args.root else None)
    app = FastAPI(title="Disconnected AI Solution Registry", version="0.1.0")
    attach_registry(app, store)

    if args.seed:
        example = Path(args.seed_path) if args.seed_path else _repo_example()
        if example.is_dir():
            public = args.public_url or f"http://{args.host}:{args.port}"
            seed_example(RegistryService(store), example_root=example, public_base_url=public)
            print(f"Seeded example from {example}", file=sys.stderr)
        else:
            print(f"Seed path missing: {example}", file=sys.stderr)

    print(f"Registry → http://{args.host}:{args.port}/api/registry/health", file=sys.stderr)
    print(f"Store root: {getattr(store, 'root', '(gcs)')}", file=sys.stderr)
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


def _cmd_publish(args: argparse.Namespace) -> int:
    store = get_store(args.backend, root=Path(args.root) if args.root else None)
    service = RegistryService(store)
    public = args.public_url or "http://127.0.0.1:7860"
    record = service.publish_package_dir(
        Path(args.path),
        public_base_url=public,
        check_checksums=not args.skip_checksums,
    )
    print(json.dumps({"ok": True, "solution": record.to_dict()}, indent=2))
    return 0


def _cmd_seed(args: argparse.Namespace) -> int:
    store = get_store(args.backend, root=Path(args.root) if args.root else None)
    example = Path(args.path) if args.path else _repo_example()
    public = args.public_url or "http://127.0.0.1:7860"
    record = seed_example(
        RegistryService(store),
        example_root=example,
        public_base_url=public,
    )
    print(json.dumps({"ok": True, "solution": record.to_dict()}, indent=2))
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    store = get_store(args.backend, root=Path(args.root) if args.root else None)
    items = RegistryService(store).list_solutions(latest_only=not args.all_versions)
    print(json.dumps({"ok": True, "solutions": [s.to_dict() for s in items]}, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="disconnected_ai_registry",
        description=(
            "Disconnected AI solution registry — list/publish packages, "
            "serve download metadata. Local store by default; GCS stub later."
        ),
    )
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument(
        "--backend",
        default=None,
        help="local (default) or gcs (stub)",
    )
    shared.add_argument(
        "--root",
        default=None,
        help=f"Local store root (default: {default_registry_root()})",
    )
    shared.add_argument(
        "--public-url",
        default=None,
        help="Public base URL embedded in download metadata",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    serve_p = sub.add_parser(
        "serve",
        parents=[shared],
        help="Run standalone registry HTTP API",
    )
    serve_p.add_argument("--host", default="127.0.0.1")
    serve_p.add_argument("--port", type=int, default=7870)
    serve_p.add_argument("--seed", action="store_true", help="Seed example package on start")
    serve_p.add_argument("--seed-path", default=None)
    serve_p.set_defaults(func=_cmd_serve)

    publish_p = sub.add_parser(
        "publish",
        parents=[shared],
        help="Publish a package directory into the store",
    )
    publish_p.add_argument("path", type=Path)
    publish_p.add_argument("--skip-checksums", action="store_true")
    publish_p.set_defaults(func=_cmd_publish)

    seed_p = sub.add_parser(
        "seed",
        parents=[shared],
        help="Publish the repo example General Knowledge package",
    )
    seed_p.add_argument("--path", type=Path, default=None)
    seed_p.set_defaults(func=_cmd_seed)

    list_p = sub.add_parser(
        "list",
        parents=[shared],
        help="List published solutions",
    )
    list_p.add_argument("--all-versions", action="store_true")
    list_p.set_defaults(func=_cmd_list)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
