"""Apache Spark stub for a future large-dump normalize job.

Intended later job (not implemented):

1. Read dump partitions (Wikipedia XML / other).
2. Normalize to plain-text documents at scale.
3. Emit chunk rows compatible with ``disconnected_ai.store.ChunkRecord``.
4. Write under the shared ``kb/`` package layout.

v1 callers should use ``python -m etl zim-normalize`` instead.
"""

from __future__ import annotations

STATUS = "stub"
SUMMARY = "Spark job skeleton reserved for dump-based ETL (v2+)."


def run_job(*_args, **_kwargs):  # pragma: no cover - explicit stub
    raise NotImplementedError(
        "Spark ETL is a stub. Use `python -m etl zim-normalize` for v1 ZIM ingest."
    )
