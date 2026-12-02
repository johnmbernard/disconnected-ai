"""Apache NiFi stub for a future dump / multi-source ingest flow.

Intended later flow (not implemented):

1. Listen / fetch Wikipedia XML dump or other corpora.
2. Map/normalize records to the same document tuple shape as ZIM extract.
3. Hand off to chunk → (optional) embed → write ``kb/`` artifacts.

v1 callers should use ``python -m etl zim-normalize`` instead.
"""

from __future__ import annotations

STATUS = "stub"
SUMMARY = "NiFi flow template reserved for dump-based ETL (v2+)."


def run_flow(*_args, **_kwargs):  # pragma: no cover - explicit stub
    raise NotImplementedError(
        "NiFi ETL is a stub. Use `python -m etl zim-normalize` for v1 ZIM ingest."
    )
