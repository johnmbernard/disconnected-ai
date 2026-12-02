"""ZIM normalize ETL job — map/normalize → kb/ artifacts (no Ollama)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from etl.conventions import chunks_path, etl_job_path, kb_dir, kb_manifest_path, vectors_path
from etl.stubs import describe_stubs
from etl.stubs import nifi as nifi_stub
from etl.stubs import spark as spark_stub
from etl.zim_normalize import main as zim_main
from etl.zim_normalize import run_zim_normalize

ROOT = Path(__file__).resolve().parents[1]
ZIM = ROOT / "data" / "zim" / "small.zim"


@pytest.mark.skipif(not ZIM.is_file(), reason="small.zim fixture missing")
def test_zim_normalize_writes_package_kb_layout(tmp_path: Path):
    out = tmp_path / "general-knowledge"
    job = run_zim_normalize(
        ZIM,
        out,
        min_chars=1,
        embed=False,
        solution_id="general-knowledge",
    )

    assert job["status"] == "ok"
    assert job["embed"] is False
    assert kb_dir(out).is_dir()
    assert chunks_path(out).is_file()
    assert kb_manifest_path(out).is_file()
    assert etl_job_path(out).is_file()
    assert not vectors_path(out).exists()

    chunks = json.loads(chunks_path(out).read_text(encoding="utf-8"))
    assert isinstance(chunks, list)
    assert len(chunks) >= 1
    assert {"id", "text", "source", "title", "path", "chunk_index"} <= set(chunks[0])
    assert chunks[0]["source"] == "zim"

    kb_manifest = json.loads(kb_manifest_path(out).read_text(encoding="utf-8"))
    assert kb_manifest["source_type"] == "zim"
    assert kb_manifest["embedded"] is False
    assert kb_manifest["chunk_count"] == len(chunks)

    sidecar = json.loads(etl_job_path(out).read_text(encoding="utf-8"))
    assert sidecar["job"] == "zim-normalize"
    assert sidecar["solution_id"] == "general-knowledge"
    assert sidecar["ingest"]["chunk_count"] == len(chunks)


@pytest.mark.skipif(not ZIM.is_file(), reason="small.zim fixture missing")
def test_zim_normalize_cli(tmp_path: Path):
    out = tmp_path / "pkg"
    code = zim_main(
        [
            "--zim",
            str(ZIM),
            "--out",
            str(out),
            "--min-chars",
            "1",
            "--solution-id",
            "general-knowledge",
        ]
    )
    assert code == 0
    assert chunks_path(out).is_file()


def test_zim_normalize_missing_zim(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        run_zim_normalize(tmp_path / "missing.zim", tmp_path / "out", embed=False)


def test_stubs_are_explicit():
    text = describe_stubs()
    assert "NiFi" in text
    assert "Spark" in text
    with pytest.raises(NotImplementedError):
        nifi_stub.run_flow()
    with pytest.raises(NotImplementedError):
        spark_stub.run_job()
