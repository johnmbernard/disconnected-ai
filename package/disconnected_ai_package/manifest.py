"""Validate and scaffold Disconnected AI solution packages (format v1)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FORMAT_VERSION = 1
REPLACE_POLICY = "device_singleton"
# Always required under kb/ after normalize (LAYOUT.md).
KB_REQUIRED_FILES = ("chunks.json", "manifest.json")
# Present when ETL embed stage ran (kb/manifest.json embedded=true).
KB_VECTORS_NAME = "vectors.faiss"
# Convenience: full trio when publishing an offline RAG package.
KB_FILES = (*KB_REQUIRED_FILES, KB_VECTORS_NAME)

_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$"
)
_SHA256_RE = re.compile(r"^[a-f0-9]{64}$")


@dataclass
class ValidationError:
    path: str
    message: str


@dataclass
class ValidationResult:
    ok: bool
    errors: list[ValidationError] = field(default_factory=list)

    def raise_if_invalid(self) -> None:
        if self.ok:
            return
        details = "; ".join(f"{e.path}: {e.message}" for e in self.errors)
        raise ValueError(f"Invalid solution package ({len(self.errors)} error(s)): {details}")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _err(errors: list[ValidationError], path: str, message: str) -> None:
    errors.append(ValidationError(path=path, message=message))


def _require_str(
    errors: list[ValidationError],
    data: dict[str, Any],
    key: str,
    *,
    prefix: str = "",
) -> str | None:
    loc = f"{prefix}{key}" if prefix else key
    if key not in data:
        _err(errors, loc, "missing required field")
        return None
    value = data[key]
    if not isinstance(value, str) or not value:
        _err(errors, loc, "must be a non-empty string")
        return None
    return value


def validate_manifest_dict(data: Any) -> ValidationResult:
    """Structural validation of a root solution manifest (no filesystem)."""
    errors: list[ValidationError] = []
    if not isinstance(data, dict):
        return ValidationResult(ok=False, errors=[ValidationError("$", "manifest must be a JSON object")])

    if data.get("format_version") != FORMAT_VERSION:
        _err(errors, "format_version", f"must be {FORMAT_VERSION}")

    name = _require_str(errors, data, "name")
    if name is not None and len(name) > 128:
        _err(errors, "name", "must be at most 128 characters")

    slug = _require_str(errors, data, "slug")
    if slug is not None and not _SLUG_RE.match(slug):
        _err(errors, "slug", "must match ^[a-z0-9]+(?:-[a-z0-9]+)*$")

    version = _require_str(errors, data, "version")
    if version is not None and not _SEMVER_RE.match(version):
        _err(errors, "version", "must be semver (MAJOR.MINOR.PATCH[…])")

    policy = _require_str(errors, data, "replace_policy")
    if policy is not None and policy != REPLACE_POLICY:
        _err(errors, "replace_policy", f"v1 requires '{REPLACE_POLICY}'")

    created = _require_str(errors, data, "created_at")
    if created is not None:
        try:
            datetime.fromisoformat(created.replace("Z", "+00:00"))
        except ValueError:
            _err(errors, "created_at", "must be ISO-8601 date-time")

    min_app = data.get("min_app_version")
    if min_app is not None:
        if not isinstance(min_app, str) or not re.match(
            r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$", min_app
        ):
            _err(errors, "min_app_version", "must be MAJOR.MINOR.PATCH")

    kb = data.get("kb")
    if not isinstance(kb, dict):
        _err(errors, "kb", "must be an object")
    else:
        if kb.get("path") != "kb":
            _err(errors, "kb.path", "must be 'kb' (ETL-owned directory)")
        files = kb.get("files")
        if files is not None:
            if not isinstance(files, list) or not files:
                _err(errors, "kb.files", "when present must be a non-empty list")
            else:
                unknown = [f for f in files if f not in KB_FILES]
                missing_required = [f for f in KB_REQUIRED_FILES if f not in files]
                if unknown:
                    _err(
                        errors,
                        "kb.files",
                        f"unknown KB artifacts: {unknown}; allowed {list(KB_FILES)}",
                    )
                if missing_required:
                    _err(
                        errors,
                        "kb.files",
                        f"must include required ETL artifacts {list(KB_REQUIRED_FILES)}",
                    )

    model = data.get("model")
    if not isinstance(model, dict):
        _err(errors, "model", "must be an object")
    else:
        if model.get("path") != "model":
            _err(errors, "model.path", "must be 'model'")
        status = model.get("status")
        if status not in ("placeholder", "ready"):
            _err(errors, "model.status", "must be 'placeholder' or 'ready'")
        for key in ("descriptor", "weights"):
            value = model.get(key)
            if not isinstance(value, str) or not value.startswith("model/"):
                _err(errors, f"model.{key}", "must be a path under model/")

    files = data.get("files")
    if not isinstance(files, dict) or not files:
        _err(errors, "files", "must be a non-empty object of path → {sha256}")
    else:
        for rel, meta in files.items():
            if not isinstance(rel, str) or not rel:
                _err(errors, "files", "keys must be non-empty relative paths")
                continue
            if not isinstance(meta, dict) or "sha256" not in meta:
                _err(errors, f"files.{rel}", "must be an object with sha256")
                continue
            digest = meta.get("sha256")
            if not isinstance(digest, str) or not _SHA256_RE.match(digest):
                _err(errors, f"files.{rel}.sha256", "must be 64 lowercase hex chars")

    return ValidationResult(ok=not errors, errors=errors)


def validate_package(root: Path | str, *, check_checksums: bool = True) -> ValidationResult:
    """Validate a solution package directory against format v1."""
    root_path = Path(root)
    errors: list[ValidationError] = []

    manifest_path = root_path / "manifest.json"
    if not manifest_path.is_file():
        return ValidationResult(
            ok=False,
            errors=[ValidationError("manifest.json", "file not found")],
        )

    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return ValidationResult(
            ok=False,
            errors=[ValidationError("manifest.json", f"invalid JSON: {exc}")],
        )

    structural = validate_manifest_dict(data)
    errors.extend(structural.errors)

    # ETL-owned kb/ — presence only; do not rewrite ETL fields (LAYOUT.md)
    kb_dir = root_path / "kb"
    kb_manifest: dict[str, Any] | None = None
    if not kb_dir.is_dir():
        _err(errors, "kb", "ETL-owned directory missing")
    else:
        for name in KB_REQUIRED_FILES:
            if not (kb_dir / name).is_file():
                _err(errors, f"kb/{name}", "required ETL artifact missing")
        kb_manifest_path = kb_dir / "manifest.json"
        if kb_manifest_path.is_file():
            try:
                loaded = json.loads(kb_manifest_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    kb_manifest = loaded
            except json.JSONDecodeError as exc:
                _err(errors, "kb/manifest.json", f"invalid JSON: {exc}")
        vectors_path = kb_dir / KB_VECTORS_NAME
        embedded = bool(kb_manifest.get("embedded")) if kb_manifest else False
        if embedded and not vectors_path.is_file():
            _err(
                errors,
                f"kb/{KB_VECTORS_NAME}",
                "required when kb/manifest.json has embedded=true",
            )
        declared = []
        if isinstance(data, dict) and isinstance(data.get("kb"), dict):
            declared = data["kb"].get("files") or []
        if KB_VECTORS_NAME in declared and not vectors_path.is_file():
            _err(errors, f"kb/{KB_VECTORS_NAME}", "listed in kb.files but missing on disk")

    model = data.get("model") if isinstance(data, dict) else None
    if isinstance(model, dict):
        for key in ("descriptor", "weights"):
            rel = model.get(key)
            if isinstance(rel, str):
                path = root_path / rel
                if not path.is_file():
                    _err(errors, rel, "file listed in model block is missing")

    files = data.get("files") if isinstance(data, dict) else None
    if isinstance(files, dict) and check_checksums:
        for rel, meta in files.items():
            if not isinstance(rel, str) or not isinstance(meta, dict):
                continue
            path = root_path / rel
            if not path.is_file():
                _err(errors, rel, "checksum entry missing on disk")
                continue
            expected = meta.get("sha256")
            if not isinstance(expected, str):
                continue
            actual = sha256_file(path)
            if actual != expected:
                _err(errors, rel, f"sha256 mismatch (expected {expected}, got {actual})")

        required_paths = [f"kb/{name}" for name in KB_REQUIRED_FILES]
        if (kb_dir / KB_VECTORS_NAME).is_file():
            required_paths.append(f"kb/{KB_VECTORS_NAME}")
        if isinstance(model, dict):
            for key in ("descriptor", "weights"):
                rel = model.get(key)
                if isinstance(rel, str):
                    required_paths.append(rel)
        for rel in required_paths:
            if rel not in files:
                _err(errors, "files", f"missing checksum entry for {rel}")

    return ValidationResult(ok=not errors, errors=errors)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def scaffold_package(
    out: Path | str,
    *,
    name: str,
    slug: str,
    version: str,
    description: str | None = None,
    model_status: str = "placeholder",
    include_kb_stubs: bool = True,
) -> Path:
    """
    Create a minimal valid package directory.

    When ``include_kb_stubs`` is True, writes tiny ETL-shaped stubs under ``kb/``
    so validators pass. Real packages should copy ETL output into ``kb/`` instead.
    """
    root = Path(out)
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(f"Refusing to scaffold into non-empty directory: {root}")

    root.mkdir(parents=True, exist_ok=True)
    kb_dir = root / "kb"
    model_dir = root / "model"
    kb_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)

    if include_kb_stubs:
        (kb_dir / "chunks.json").write_text("[]\n", encoding="utf-8")
        (kb_dir / "vectors.faiss").write_bytes(b"FAISS_PLACEHOLDER\n")
        _write_json(
            kb_dir / "manifest.json",
            {
                "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "chunk_count": 0,
                "chunk_max_words": 200,
                "source_type": "stub",
                "embedded": True,
                "dimensions": 0,
                "embed_model": "stub",
                "note": "ETL-owned stub; replace with real ETL output (python -m etl zim-normalize).",
            },
        )

    model_descriptor = {
        "format": "placeholder",
        "framework": "none",
        "name": f"{slug}-stub",
        "version": "0.0.0",
        "notes": "v1 on-device model placeholder. Not for field inference.",
    }
    _write_json(model_dir / "model.json", model_descriptor)
    weights_path = model_dir / "weights.placeholder"
    weights_path.write_text(
        "Disconnected AI v1 model placeholder — replace with on-device weights.\n",
        encoding="utf-8",
    )

    file_map: dict[str, dict[str, str]] = {}
    for rel in (
        "kb/chunks.json",
        "kb/vectors.faiss",
        "kb/manifest.json",
        "model/model.json",
        "model/weights.placeholder",
    ):
        file_map[rel] = {"sha256": sha256_file(root / rel)}

    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest: dict[str, Any] = {
        "format_version": FORMAT_VERSION,
        "name": name,
        "slug": slug,
        "version": version,
        "replace_policy": REPLACE_POLICY,
        "created_at": created_at,
        "min_app_version": "0.1.0",
        "kb": {"path": "kb", "files": list(KB_FILES)},
        "model": {
            "path": "model",
            "status": model_status,
            "descriptor": "model/model.json",
            "weights": "model/weights.placeholder",
        },
        "files": file_map,
        "source": {"type": "zim", "label": "scaffold"},
    }
    if description:
        manifest["description"] = description

    _write_json(root / "manifest.json", manifest)

    result = validate_package(root)
    result.raise_if_invalid()
    return root
