"""Build and inspect ``.dasol`` archives (ZIP of solution-root)."""

from __future__ import annotations

import hashlib
import json
import tempfile
import zipfile
from pathlib import Path
from typing import Any

# Sidecar produced by ETL; strip from publish archives (LAYOUT.md).
_SKIP_NAMES = frozenset({"etl-job.json", ".DS_Store"})


def archive_filename(slug: str, version: str) -> str:
    return f"{slug}-{version}.dasol"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_dasol(package_root: Path, dest: Path) -> dict[str, Any]:
    """
    Zip ``package_root`` into ``dest`` (``.dasol``).

    Archive root contains ``manifest.json``, ``kb/``, ``model/`` (and optional
    ``runtime/``). ETL sidecar ``etl-job.json`` is omitted.
    """
    root = package_root.resolve()
    if not (root / "manifest.json").is_file():
        raise ValueError(f"Missing root manifest.json under {root}")

    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.unlink()

    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if path.name in _SKIP_NAMES:
                continue
            # Never nest absolute paths; keep package-relative.
            if rel.startswith(".."):
                raise ValueError(f"Refusing path outside package root: {rel}")
            zf.write(path, arcname=rel)

    return {
        "path": str(dest.resolve()),
        "filename": dest.name,
        "sha256": sha256_file(dest),
        "size_bytes": dest.stat().st_size,
    }


def read_manifest_from_dasol(archive: Path) -> dict[str, Any]:
    with zipfile.ZipFile(archive, "r") as zf:
        try:
            raw = zf.read("manifest.json")
        except KeyError as exc:
            raise ValueError("Archive missing root manifest.json") from exc
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("manifest.json must be a JSON object")
    return data


def extract_dasol(archive: Path, dest_dir: Path) -> Path:
    """Extract archive into ``dest_dir`` (must be empty or new). Returns dest_dir."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    if any(dest_dir.iterdir()):
        raise FileExistsError(f"Extract destination is not empty: {dest_dir}")
    with zipfile.ZipFile(archive, "r") as zf:
        # Zip-slip guard
        for info in zf.infolist():
            name = info.filename
            if name.startswith("/") or ".." in Path(name).parts:
                raise ValueError(f"Unsafe archive member: {name}")
        zf.extractall(dest_dir)
    return dest_dir


def package_root_from_upload(archive: Path) -> tuple[Path, tempfile.TemporaryDirectory[str]]:
    """Extract uploaded ``.dasol`` to a temp dir; caller must keep the temp alive."""
    tmp = tempfile.TemporaryDirectory(prefix="dasol-")
    root = extract_dasol(archive, Path(tmp.name) / "package")
    return root, tmp
