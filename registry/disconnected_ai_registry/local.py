"""Local filesystem solution store mirroring the documented GCS object layout."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO

from disconnected_ai_registry.archive import archive_filename
from disconnected_ai_registry.models import (
    DownloadInfo,
    IndexDocument,
    RegistryRecord,
    SolutionSummary,
)
from disconnected_ai_registry.store import SolutionStore


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


class LocalSolutionStore(SolutionStore):
    """
    Writes under ``{root}/solutions/…`` — same key shape as future Cloud Store.

    Download URLs point at this process's registry HTTP routes (not signed GCS).
    """

    backend = "local"

    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()
        self.solutions_dir = self.root / "solutions"
        self.solutions_dir.mkdir(parents=True, exist_ok=True)
        index = self._index_path()
        if not index.is_file():
            _write_json(
                index,
                IndexDocument(format_version=1, updated_at=_utc_now(), solutions=[]).to_dict(),
            )

    def _index_path(self) -> Path:
        return self.solutions_dir / "index.json"

    def _version_dir(self, slug: str, version: str) -> Path:
        return self.solutions_dir / slug / version

    def _publish_meta_path(self, slug: str, version: str) -> Path:
        return self._version_dir(slug, version) / "publish.json"

    def _manifest_path(self, slug: str, version: str) -> Path:
        return self._version_dir(slug, version) / "manifest.json"

    def _archive_path(self, slug: str, version: str) -> Path:
        return self._version_dir(slug, version) / archive_filename(slug, version)

    def exists(self, slug: str, version: str) -> bool:
        return self._publish_meta_path(slug, version).is_file() and self._archive_path(
            slug, version
        ).is_file()

    def _load_publish(self, slug: str, version: str) -> dict[str, Any] | None:
        path = self._publish_meta_path(slug, version)
        if not path.is_file():
            return None
        return _read_json(path)

    def _record_from_disk(
        self, slug: str, version: str, *, public_base_url: str
    ) -> RegistryRecord | None:
        meta = self._load_publish(slug, version)
        manifest_path = self._manifest_path(slug, version)
        if meta is None or not manifest_path.is_file():
            return None
        manifest = _read_json(manifest_path)
        filename = meta.get("archive_filename") or archive_filename(slug, version)
        base = public_base_url.rstrip("/")
        download = DownloadInfo(
            filename=filename,
            sha256=str(meta["archive_sha256"]),
            size_bytes=int(meta["archive_size_bytes"]),
            url=f"{base}/api/registry/solutions/{slug}/{version}/archive",
            backend="local",
            expires_at=None,
        )
        return RegistryRecord(
            slug=slug,
            version=version,
            name=str(manifest.get("name") or slug),
            replace_policy=str(manifest.get("replace_policy") or "device_singleton"),
            published_at=str(meta.get("published_at") or ""),
            manifest=manifest,
            archive=download,
            description=manifest.get("description") if isinstance(manifest.get("description"), str) else None,
            min_app_version=manifest.get("min_app_version")
            if isinstance(manifest.get("min_app_version"), str)
            else None,
            model_status=(manifest.get("model") or {}).get("status")
            if isinstance(manifest.get("model"), dict)
            else None,
            source=manifest.get("source") if isinstance(manifest.get("source"), dict) else None,
        )

    def _scan_all(self) -> list[tuple[str, str]]:
        pairs: list[tuple[str, str]] = []
        if not self.solutions_dir.is_dir():
            return pairs
        for slug_dir in sorted(self.solutions_dir.iterdir()):
            if not slug_dir.is_dir() or slug_dir.name.startswith("."):
                continue
            for version_dir in sorted(slug_dir.iterdir()):
                if not version_dir.is_dir():
                    continue
                if self.exists(slug_dir.name, version_dir.name):
                    pairs.append((slug_dir.name, version_dir.name))
        return pairs

    def list_solutions(self, *, latest_only: bool = True) -> list[SolutionSummary]:
        # Prefer index.json; rebuild summaries from disk if stale/empty.
        pairs = self._scan_all()
        records: list[RegistryRecord] = []
        for slug, version in pairs:
            record = self._record_from_disk(slug, version, public_base_url="")
            if record is not None:
                # Empty base is fine for listing (urls filled on get).
                records.append(record)

        if not latest_only:
            records.sort(key=lambda r: (r.slug, r.published_at), reverse=False)
            # Newest first within slug via published_at then version string.
            records.sort(key=lambda r: (r.slug, r.published_at), reverse=True)
            return [r.summary() for r in records]

        latest: dict[str, RegistryRecord] = {}
        for record in records:
            current = latest.get(record.slug)
            if current is None or record.published_at >= current.published_at:
                latest[record.slug] = record
        return [latest[k].summary() for k in sorted(latest)]

    def list_versions(self, slug: str) -> list[SolutionSummary]:
        slug_dir = self.solutions_dir / slug
        if not slug_dir.is_dir():
            return []
        out: list[RegistryRecord] = []
        for version_dir in slug_dir.iterdir():
            if not version_dir.is_dir():
                continue
            record = self._record_from_disk(slug, version_dir.name, public_base_url="")
            if record is not None:
                out.append(record)
        out.sort(key=lambda r: r.published_at, reverse=True)
        return [r.summary() for r in out]

    def get(self, slug: str, version: str, *, public_base_url: str) -> RegistryRecord | None:
        return self._record_from_disk(slug, version, public_base_url=public_base_url)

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
        manifest = _read_json(package_root / "manifest.json")
        slug = str(manifest["slug"])
        version = str(manifest["version"])
        dest_dir = self._version_dir(slug, version)
        dest_dir.mkdir(parents=True, exist_ok=True)

        dest_manifest = self._manifest_path(slug, version)
        _write_json(dest_manifest, manifest)

        dest_archive = self._archive_path(slug, version)
        data = archive_path.read_bytes()
        dest_archive.write_bytes(data)

        meta = {
            "slug": slug,
            "version": version,
            "published_at": published_at,
            "backend": "local",
            "archive_filename": dest_archive.name,
            "archive_sha256": archive_sha256,
            "archive_size_bytes": archive_size,
            "package_root_copied": False,
        }
        _write_json(self._publish_meta_path(slug, version), meta)
        self._rebuild_index()
        record = self.get(slug, version, public_base_url=public_base_url)
        assert record is not None
        return record

    def open_archive(self, slug: str, version: str) -> tuple[BinaryIO, str, int]:
        path = self._archive_path(slug, version)
        if not path.is_file():
            raise FileNotFoundError(f"Archive not found for {slug}@{version}")
        handle = path.open("rb")
        return handle, path.name, path.stat().st_size

    def _rebuild_index(self) -> None:
        summaries = self.list_solutions(latest_only=False)
        doc = IndexDocument(
            format_version=1,
            updated_at=_utc_now(),
            solutions=[s.to_dict() for s in summaries],
        )
        _write_json(self._index_path(), doc.to_dict())
