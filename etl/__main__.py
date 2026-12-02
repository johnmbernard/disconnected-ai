"""``python -m etl <command>`` entrypoint."""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        prog="python -m etl",
        description="Disconnected AI ETL jobs (local/offline).",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser(
        "zim-normalize",
        help="ZIM → map/normalize → chunked KB artifacts",
        add_help=False,
    )
    sub.add_parser(
        "stubs",
        help="Show NiFi/Spark stub status for later dump-based ETL",
    )

    # Allow `python -m etl zim-normalize --zim ...` without forcing users
    # through a nested help tree for the job's own flags.
    if not argv or argv[0] in {"-h", "--help"}:
        parser.print_help()
        return 0

    command = argv[0]
    rest = argv[1:]

    if command == "zim-normalize":
        from etl.zim_normalize import main as zim_main

        return zim_main(rest)

    if command == "stubs":
        from etl.stubs import describe_stubs

        print(describe_stubs())
        return 0

    parser.error(f"Unknown command: {command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
