"""Synapse connected-admin: ZIM upload + normalize/ETL job kickoff."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from disconnected_ai.app import create_app
from disconnected_ai.config import Settings
from disconnected_ai.jobs import JOB_MANAGER, JobManager


ROOT = Path(__file__).resolve().parents[1]
ZIM = ROOT / "data" / "zim" / "small.zim"


@pytest.fixture()
def client(tmp_path: Path):
    # Isolate job registry + knowledge output per test.
    import disconnected_ai.app as app_mod
    import disconnected_ai.jobs as jobs_mod

    manager = JobManager()
    jobs_mod.JOB_MANAGER = manager
    app_mod.JOB_MANAGER = manager

    settings = Settings(knowledge_dir=tmp_path / "knowledge")
    return TestClient(create_app(settings))


@pytest.mark.skipif(not ZIM.is_file(), reason="small.zim fixture missing")
def test_synapse_page_and_upload_normalize_job(client: TestClient, tmp_path: Path):
    page = client.get("/synapse")
    assert page.status_code == 200
    assert "Synapse" in page.text
    assert "/static/synapse.js" in page.text

    with ZIM.open("rb") as handle:
        upload = client.post(
            "/api/synapse/upload",
            files={"file": ("small.zim", handle, "application/octet-stream")},
        )
    assert upload.status_code == 200
    payload = upload.json()
    assert payload["ok"] is True
    assert payload["filename"].endswith(".zim")
    assert Path(payload["path"]).is_file()
    assert "zim" in payload

    created = client.post(
        "/api/synapse/jobs",
        json={
            "zim_path": payload["path"],
            "solution_name": "General Knowledge",
            "article_limit": 5,
            "mode": "normalize",
        },
    )
    assert created.status_code == 200
    job = created.json()
    assert job["status"] in {"queued", "running", "succeeded"}
    assert job["mode"] == "normalize"
    job_id = job["id"]

    deadline = time.time() + 15
    final = job
    while time.time() < deadline:
        final = client.get(f"/api/synapse/jobs/{job_id}").json()
        if final["status"] in {"succeeded", "failed"}:
            break
        time.sleep(0.05)

    assert final["status"] == "succeeded", final.get("error")
    assert final["result"] is not None
    assert final["result"]["job"] == "zim-normalize"
    assert final["result"]["embed"] is False
    assert (final["result"]["chunk_count"] or 0) >= 1
    artifact = Path(final["result"]["artifact_path"])
    assert artifact.is_file()
    kb_dir = Path(final["result"]["kb_dir"])
    assert (kb_dir / "chunks.json").is_file()
    assert (kb_dir / "manifest.json").is_file()

    listed = client.get("/api/synapse/jobs").json()
    assert any(item["id"] == job_id for item in listed["jobs"])


def test_synapse_rejects_non_zim(client: TestClient):
    response = client.post(
        "/api/synapse/upload",
        files={"file": ("notes.txt", b"not a zim", "text/plain")},
    )
    assert response.status_code == 400


def test_synapse_job_missing_path(client: TestClient):
    response = client.post(
        "/api/synapse/jobs",
        json={"zim_path": "/tmp/does-not-exist.zim", "mode": "normalize"},
    )
    assert response.status_code == 404
