"""Contract tests for the solution package format (package/)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_SRC = ROOT / "package"
EXAMPLE = PACKAGE_SRC / "examples" / "general-knowledge-0.1.0"

sys.path.insert(0, str(PACKAGE_SRC))

from disconnected_ai_package.manifest import (  # noqa: E402
    KB_FILES,
    KB_REQUIRED_FILES,
    KB_VECTORS_NAME,
    REPLACE_POLICY,
    scaffold_package,
    validate_manifest_dict,
    validate_package,
)


def test_layout_md_documents_etl_kb_ownership():
    layout = (PACKAGE_SRC / "LAYOUT.md").read_text(encoding="utf-8")
    assert "etl" in layout.lower()
    assert "kb/" in layout
    for name in KB_REQUIRED_FILES:
        assert name in layout
    assert KB_VECTORS_NAME in layout
    assert "model/" in layout
    assert "manifest.json" in layout
    assert "package format" in layout.lower() or "package-format" in layout


def test_example_package_validates():
    result = validate_package(EXAMPLE)
    assert result.ok, [f"{e.path}: {e.message}" for e in result.errors]


def test_example_manifest_replace_policy():
    data = json.loads((EXAMPLE / "manifest.json").read_text(encoding="utf-8"))
    assert data["replace_policy"] == REPLACE_POLICY
    assert data["kb"]["path"] == "kb"
    assert data["model"]["status"] == "placeholder"


def test_validate_rejects_missing_required_kb_artifact(tmp_path):
    dest = tmp_path / "pkg"
    scaffold_package(
        dest,
        name="Test",
        slug="test",
        version="0.0.1",
    )
    (dest / "kb" / "chunks.json").unlink()
    result = validate_package(dest)
    assert not result.ok
    assert any(e.path == "kb/chunks.json" for e in result.errors)


def test_vectors_optional_when_not_embedded(tmp_path):
    dest = tmp_path / "pkg"
    scaffold_package(dest, name="Test", slug="test", version="0.0.1")
    (dest / "kb" / KB_VECTORS_NAME).unlink()
    kb_manifest = json.loads((dest / "kb" / "manifest.json").read_text(encoding="utf-8"))
    kb_manifest["embedded"] = False
    (dest / "kb" / "manifest.json").write_text(
        json.dumps(kb_manifest, indent=2) + "\n", encoding="utf-8"
    )
    root = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
    root["kb"]["files"] = list(KB_REQUIRED_FILES)
    del root["files"][f"kb/{KB_VECTORS_NAME}"]
    # refresh checksums for remaining files
    from disconnected_ai_package.manifest import sha256_file

    for rel in list(root["files"]):
        root["files"][rel] = {"sha256": sha256_file(dest / rel)}
    root["files"]["kb/manifest.json"] = {
        "sha256": sha256_file(dest / "kb" / "manifest.json")
    }
    (dest / "manifest.json").write_text(json.dumps(root, indent=2) + "\n", encoding="utf-8")
    result = validate_package(dest)
    assert result.ok, [f"{e.path}: {e.message}" for e in result.errors]


def test_vectors_required_when_embedded(tmp_path):
    dest = tmp_path / "pkg"
    scaffold_package(dest, name="Test", slug="test", version="0.0.1")
    (dest / "kb" / KB_VECTORS_NAME).unlink()
    result = validate_package(dest, check_checksums=False)
    assert not result.ok
    assert any(e.path == f"kb/{KB_VECTORS_NAME}" for e in result.errors)


def test_validate_rejects_checksum_tamper(tmp_path):
    dest = tmp_path / "pkg"
    scaffold_package(dest, name="Test", slug="test", version="0.0.1")
    weights = dest / "model" / "weights.placeholder"
    weights.write_text("tampered\n", encoding="utf-8")
    result = validate_package(dest)
    assert not result.ok
    assert any("sha256 mismatch" in e.message for e in result.errors)


def test_manifest_dict_rejects_wrong_replace_policy():
    data = json.loads((EXAMPLE / "manifest.json").read_text(encoding="utf-8"))
    data["replace_policy"] = "side_by_side"
    result = validate_manifest_dict(data)
    assert not result.ok
    assert any(e.path == "replace_policy" for e in result.errors)


def test_scaffold_round_trip(tmp_path):
    dest = tmp_path / "general-knowledge-9.9.9"
    scaffold_package(
        dest,
        name="General Knowledge",
        slug="general-knowledge",
        version="9.9.9",
        description="round trip",
    )
    assert (dest / "kb" / "chunks.json").is_file()
    assert (dest / "model" / "model.json").is_file()
    validate_package(dest).raise_if_invalid()


def test_schema_file_exists():
    schema = PACKAGE_SRC / "schemas" / "manifest.schema.json"
    assert schema.is_file()
    payload = json.loads(schema.read_text(encoding="utf-8"))
    assert payload["properties"]["format_version"]["const"] == 1
    assert payload["properties"]["replace_policy"]["const"] == "device_singleton"
