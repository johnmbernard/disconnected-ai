"""Optional NiFi / Spark scaffolding for a later dump-based ETL path.

v1 ships the Python ZIM normalize job only. These stubs document the seams
where Apache NiFi or Spark can own map/normalize later without changing the
``package/LAYOUT.md`` KB contract.
"""

from __future__ import annotations

from etl.stubs import nifi as nifi_stub
from etl.stubs import spark as spark_stub


def describe_stubs() -> str:
    return "\n".join(
        [
            "ETL stubs (not implemented in v1):",
            f"  - NiFi:  {nifi_stub.STATUS} — {nifi_stub.SUMMARY}",
            f"  - Spark: {spark_stub.STATUS} — {spark_stub.SUMMARY}",
            "KB output contract stays package/LAYOUT.md (kb/chunks.json + manifest).",
        ]
    )
