"""Pluggable solution object store (local now; GCS later)."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO

from disconnected_ai_registry.models import RegistryRecord, SolutionSummary


class SolutionStore(ABC):
    """
    Cloud Store–shaped interface.

    Object key layout (same for local root and future ``gs://…/solutions/``):

    ```
    solutions/
      index.json
      {slug}/{version}/manifest.json
      {slug}/{version}/{slug}-{version}.dasol
      {slug}/{version}/publish.json
    ```
    """

    backend: str

    @abstractmethod
    def list_solutions(self, *, latest_only: bool = True) -> list[SolutionSummary]:
        """Return published solutions (latest per slug by default)."""

    @abstractmethod
    def list_versions(self, slug: str) -> list[SolutionSummary]:
        """All published versions for ``slug`` (newest first)."""

    @abstractmethod
    def get(self, slug: str, version: str, *, public_base_url: str) -> RegistryRecord | None:
        """Full record including download metadata, or None."""

    @abstractmethod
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
        """
        Persist validated package + ``.dasol``.

        ``package_root`` must already pass package-format validation.
        Overwrites the same ``slug``/``version`` if republished.
        """

    @abstractmethod
    def open_archive(self, slug: str, version: str) -> tuple[BinaryIO, str, int]:
        """
        Open the ``.dasol`` for streaming.

        Returns ``(fileobj, filename, size_bytes)``. Caller closes ``fileobj``.
        """

    @abstractmethod
    def exists(self, slug: str, version: str) -> bool:
        ...


def default_registry_root() -> Path:
    env = os.environ.get("DISCONNECTED_REGISTRY_ROOT", "").strip()
    if env:
        return Path(env).expanduser().resolve()
    # Default under repo-relative data/ when cwd is monorepo; else ~/.cache.
    cwd = Path.cwd()
    candidate = cwd / "data" / "registry"
    if (cwd / "package").is_dir() or (cwd / "disconnected_ai").is_dir():
        return candidate.resolve()
    return (Path.home() / ".cache" / "disconnected-ai" / "registry").resolve()


def get_store(
    backend: str | None = None,
    *,
    root: Path | None = None,
) -> SolutionStore:
    """
    Factory for registry backends.

    ``DISCONNECTED_REGISTRY_BACKEND``: ``local`` (default) or ``gcs``.
    GCS requires future credentials / bucket config — stub raises until wired.
    """
    kind = (backend or os.environ.get("DISCONNECTED_REGISTRY_BACKEND", "local")).strip().lower()
    if kind in ("", "local", "filesystem", "fs"):
        from disconnected_ai_registry.local import LocalSolutionStore

        return LocalSolutionStore(root or default_registry_root())
    if kind in ("gcs", "gcp", "google"):
        from disconnected_ai_registry.gcs import GcsSolutionStore

        return GcsSolutionStore.from_env()
    raise ValueError(
        f"Unknown registry backend {kind!r}; use 'local' (default) or 'gcs' (stub)."
    )
