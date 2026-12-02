"""CLI: python -m disconnected_ai_package validate|scaffold …"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from disconnected_ai_package.manifest import scaffold_package, validate_package


def _cmd_validate(args: argparse.Namespace) -> int:
    result = validate_package(args.path, check_checksums=not args.skip_checksums)
    if result.ok:
        print(f"OK: {args.path}")
        return 0
    for error in result.errors:
        print(f"ERROR {error.path}: {error.message}", file=sys.stderr)
    return 1


def _cmd_scaffold(args: argparse.Namespace) -> int:
    root = scaffold_package(
        args.out,
        name=args.name,
        slug=args.slug,
        version=args.version,
        description=args.description,
    )
    print(json.dumps({"ok": True, "path": str(root)}, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="disconnected_ai_package",
        description="Validate or scaffold Disconnected AI solution packages (format v1).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    validate_p = sub.add_parser("validate", help="Validate a package directory")
    validate_p.add_argument("path", type=Path)
    validate_p.add_argument(
        "--skip-checksums",
        action="store_true",
        help="Only check structure / required files",
    )
    validate_p.set_defaults(func=_cmd_validate)

    scaffold_p = sub.add_parser("scaffold", help="Create a stub package directory")
    scaffold_p.add_argument("--name", required=True)
    scaffold_p.add_argument("--slug", required=True)
    scaffold_p.add_argument("--version", required=True)
    scaffold_p.add_argument("--out", type=Path, required=True)
    scaffold_p.add_argument("--description", default=None)
    scaffold_p.set_defaults(func=_cmd_scaffold)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
