"""GCS Cloud Store backend stub — plug-in shape only; no provisioning."""

from __future__ import annotations

import os
from pathlib import Path
from typing import BinaryIO

from disconnected_ai_registry.models import RegistryRecord, SolutionSummary
from disconnected_ai_registry.store import SolutionStore


class GcsNotConfiguredError(RuntimeError):
    """Raised until Beastnard completes paced GCP MCP auth and wiring."""


class GcsSolutionStore(SolutionStore):
    """
    Future Google Cloud Storage backend.

    Intended object layout (same keys as local)::

        gs://{bucket}/solutions/index.json
        gs://{bucket}/solutions/{slug}/{version}/manifest.json
        gs://{bucket}/solutions/{slug}/{version}/{slug}-{version}.dasol
        gs://{bucket}/solutions/{slug}/{version}/publish.json

    Download metadata would return **signed URLs** (``backend: gcs``) instead of
    streaming through this API. No buckets, IAM, or MCP provisioning here.
    """

    backend = "gcs"

    def __init__(self, *, bucket: str, prefix: str = "solutions") -> None:
        self.bucket = bucket
        self.prefix = prefix.strip("/") or "solutions"

    @classmethod
    def from_env(cls) -> GcsSolutionStore:
        bucket = os.environ.get("DISCONNECTED_GCS_BUCKET", "").strip()
        prefix = os.environ.get("DISCONNECTED_GCS_PREFIX", "solutions").strip()
        if not bucket:
            raise GcsNotConfiguredError(
                "GCS registry backend selected but DISCONNECTED_GCS_BUCKET is unset. "
                "Use DISCONNECTED_REGISTRY_BACKEND=local until Cloud Store is provisioned."
            )
        return cls(bucket=bucket, prefix=prefix or "solutions")

    def _nyi(self) -> None:
        raise GcsNotConfiguredError(
            f"GCS store for gs://{self.bucket}/{self.prefix}/ is not implemented yet. "
            "No GCP provisioning in v1 registry work; keep backend=local."
        )

    def list_solutions(self, *, latest_only: bool = True) -> list[SolutionSummary]:
        self._nyi()
        return []

    def list_versions(self, slug: str) -> list[SolutionSummary]:
        self._nyi()
        return []

    def get(self, slug: str, version: str, *, public_base_url: str) -> RegistryRecord | None:
        self._nyi()
        return None

    def publish(
        self,
        *,
        package_root: Path,
        archive_path: Path,
        archive_sha256: str,
        archive_size: int,
        published_at: str,
        public_base_url: str,
    ) -> RegistryRecord:
        self._nyi()
        raise AssertionError("unreachable")

    def open_archive(self, slug: str, version: str) -> tuple[BinaryIO, str, int]:
        self._nyi()
        raise AssertionError("unreachable")

    def exists(self, slug: str, version: str) -> bool:
        self._nyi()
        return False
