"""Solution registry: local store publish / list / download metadata."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from disconnected_ai.app import create_app
from disconnected_ai.config import Settings
from disconnected_ai_registry.archive import build_dasol, read_manifest_from_dasol
from disconnected_ai_registry.gcs import GcsNotConfiguredError, GcsSolutionStore
from disconnected_ai_registry.local import LocalSolutionStore
from disconnected_ai_registry.service import RegistryService
from disconnected_ai_registry.store import get_store


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "package" / "examples" / "general-knowledge-0.1.0"


@pytest.fixture()
def registry_root(tmp_path: Path) -> Path:
    return tmp_path / "registry"


@pytest.fixture()
def client(registry_root: Path):
    store = LocalSolutionStore(registry_root)
    settings = Settings(knowledge_dir=registry_root.parent / "knowledge")
    return TestClient(create_app(settings, registry_store=store))


def test_get_store_defaults_to_local(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DISCONNECTED_REGISTRY_ROOT", str(tmp_path / "r"))
    monkeypatch.delenv("DISCONNECTED_REGISTRY_BACKEND", raising=False)
    store = get_store()
    assert store.backend == "local"
    assert isinstance(store, LocalSolutionStore)


def test_gcs_store_requires_bucket(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("DISCONNECTED_GCS_BUCKET", raising=False)
    with pytest.raises(GcsNotConfiguredError):
        get_store("gcs")


def test_gcs_store_nyi_when_bucket_set(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DISCONNECTED_GCS_BUCKET", "example-bucket")
    store = GcsSolutionStore.from_env()
    assert store.backend == "gcs"
    with pytest.raises(GcsNotConfiguredError):
        store.list_solutions()


def test_build_dasol_roundtrip(tmp_path: Path):
    assert EXAMPLE.is_dir()
    archive = tmp_path / "general-knowledge-0.1.0.dasol"
    meta = build_dasol(EXAMPLE, archive)
    assert archive.is_file()
    assert meta["size_bytes"] > 0
    assert len(meta["sha256"]) == 64
    manifest = read_manifest_from_dasol(archive)
    assert manifest["slug"] == "general-knowledge"
    assert manifest["version"] == "0.1.0"
    assert "etl-job.json" not in archive.read_bytes().decode("latin-1", errors="ignore")


def test_service_publish_and_list(registry_root: Path):
    store = LocalSolutionStore(registry_root)
    service = RegistryService(store)
    record = service.publish_package_dir(
        EXAMPLE,
        public_base_url="http://testserver",
    )
    assert record.slug == "general-knowledge"
    assert record.version == "0.1.0"
    assert record.replace_policy == "device_singleton"
    assert record.archive.backend == "local"
    assert record.archive.url.endswith(
        "/api/registry/solutions/general-knowledge/0.1.0/archive"
    )

    listed = service.list_solutions(latest_only=True)
    assert len(listed) == 1
    assert listed[0].slug == "general-knowledge"

    index = json.loads((registry_root / "solutions" / "index.json").read_text())
    assert index["format_version"] == 1
    assert any(s["slug"] == "general-knowledge" for s in index["solutions"])

    # Object layout mirrors documented Cloud Store keys.
    version_dir = registry_root / "solutions" / "general-knowledge" / "0.1.0"
    assert (version_dir / "manifest.json").is_file()
    assert (version_dir / "general-knowledge-0.1.0.dasol").is_file()
    assert (version_dir / "publish.json").is_file()


def test_registry_http_publish_list_download(client: TestClient):
    health = client.get("/api/registry/health")
    assert health.status_code == 200
    assert health.json()["backend"] == "local"

    empty = client.get("/api/registry/solutions")
    assert empty.status_code == 200
    assert empty.json()["count"] == 0

    published = client.post(
        "/api/registry/publish",
        json={"path": str(EXAMPLE)},
    )
    assert published.status_code == 200, published.text
    body = published.json()
    assert body["ok"] is True
    assert body["solution"]["slug"] == "general-knowledge"
    assert body["solution"]["manifest"]["format_version"] == 1
    assert body["solution"]["archive"]["sha256"]

    listed = client.get("/api/registry/solutions")
    assert listed.json()["count"] == 1

    versions = client.get("/api/registry/solutions/general-knowledge")
    assert versions.status_code == 200
    assert versions.json()["latest"]["version"] == "0.1.0"

    detail = client.get("/api/registry/solutions/general-knowledge/0.1.0")
    assert detail.status_code == 200
    assert detail.json()["solution"]["name"] == "General Knowledge"

    download = client.get("/api/registry/solutions/general-knowledge/0.1.0/download")
    assert download.status_code == 200
    meta = download.json()
    assert meta["replace_policy"] == "device_singleton"
    assert meta["archive"]["filename"] == "general-knowledge-0.1.0.dasol"
    assert "/archive" in meta["archive"]["url"]

    archive = client.get("/api/registry/solutions/general-knowledge/0.1.0/archive")
    assert archive.status_code == 200
    assert archive.headers["content-type"].startswith("application/zip")
    assert len(archive.content) == meta["archive"]["size_bytes"]


def test_registry_publish_rejects_invalid(client: TestClient, tmp_path: Path):
    bad = tmp_path / "bad-pkg"
    bad.mkdir()
    (bad / "manifest.json").write_text("{}", encoding="utf-8")
    response = client.post("/api/registry/publish", json={"path": str(bad)})
    assert response.status_code == 400
    assert "Invalid solution package" in response.json()["detail"]


def test_registry_upload_dasol(client: TestClient, tmp_path: Path):
    archive = tmp_path / "general-knowledge-0.1.0.dasol"
    build_dasol(EXAMPLE, archive)
    with archive.open("rb") as handle:
        response = client.post(
            "/api/registry/publish/upload",
            files={"file": ("general-knowledge-0.1.0.dasol", handle, "application/zip")},
        )
    assert response.status_code == 200, response.text
    assert response.json()["solution"]["version"] == "0.1.0"
