"""Publish / list orchestration on top of SolutionStore + package validation."""

from __future__ import annotations

import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from disconnected_ai_package.manifest import validate_package
from disconnected_ai_registry.archive import (
    archive_filename,
    build_dasol,
    extract_dasol,
    sha256_file,
)
from disconnected_ai_registry.models import RegistryRecord, SolutionSummary
from disconnected_ai_registry.store import SolutionStore


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class RegistryService:
    def __init__(self, store: SolutionStore) -> None:
        self.store = store

    def list_solutions(self, *, latest_only: bool = True) -> list[SolutionSummary]:
        return self.store.list_solutions(latest_only=latest_only)

    def list_versions(self, slug: str) -> list[SolutionSummary]:
        return self.store.list_versions(slug)

    def get(self, slug: str, version: str, *, public_base_url: str) -> RegistryRecord | None:
        return self.store.get(slug, version, public_base_url=public_base_url)

    def publish_package_dir(
        self,
        package_root: Path,
        *,
        public_base_url: str,
        check_checksums: bool = True,
    ) -> RegistryRecord:
        root = Path(package_root).resolve()
        result = validate_package(root, check_checksums=check_checksums)
        if not result.ok:
            details = "; ".join(f"{e.path}: {e.message}" for e in result.errors)
            raise ValueError(f"Invalid solution package: {details}")

        with tempfile.TemporaryDirectory(prefix="registry-publish-") as tmp:
            tmp_path = Path(tmp)
            data = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
            slug = str(data["slug"])
            version = str(data["version"])
            archive_path = tmp_path / archive_filename(slug, version)
            meta = build_dasol(root, archive_path)
            return self.store.publish(
                package_root=root,
                archive_path=archive_path,
                archive_sha256=str(meta["sha256"]),
                archive_size=int(meta["size_bytes"]),
                published_at=_utc_now(),
                public_base_url=public_base_url,
            )

    def publish_dasol(
        self,
        archive_path: Path,
        *,
        public_base_url: str,
        check_checksums: bool = True,
    ) -> RegistryRecord:
        archive = Path(archive_path).resolve()
        if not archive.is_file():
            raise FileNotFoundError(f"Archive not found: {archive}")
        if archive.suffix.lower() not in {".dasol", ".zip"}:
            raise ValueError("Publish upload must be a .dasol (or .zip) archive")

        with tempfile.TemporaryDirectory(prefix="registry-dasol-") as tmp:
            root = extract_dasol(archive, Path(tmp) / "package")
            # Rebuild through package_dir path so validation + store write share one path.
            # Copy archive aside because extract temp may be deleted after; use original.
            result = validate_package(root, check_checksums=check_checksums)
            if not result.ok:
                details = "; ".join(f"{e.path}: {e.message}" for e in result.errors)
                raise ValueError(f"Invalid solution package: {details}")

            digest = sha256_file(archive)
            size = archive.stat().st_size
            return self.store.publish(
                package_root=root,
                archive_path=archive,
                archive_sha256=digest,
                archive_size=size,
                published_at=_utc_now(),
                public_base_url=public_base_url,
            )

    def health(self) -> dict[str, Any]:
        return {
            "ok": True,
            "backend": self.store.backend,
            "solutions": len(self.store.list_solutions(latest_only=True)),
        }


def seed_example(
    service: RegistryService,
    *,
    example_root: Path,
    public_base_url: str = "http://127.0.0.1:7860",
) -> RegistryRecord:
    """Publish the repo fixture package into the configured store."""
    return service.publish_package_dir(example_root, public_base_url=public_base_url)
