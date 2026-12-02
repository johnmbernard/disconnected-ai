"""Shared path helpers aligned with ``package/LAYOUT.md``."""

from __future__ import annotations

from pathlib import Path

KB_DIRNAME = "kb"
CHUNKS_NAME = "chunks.json"
KB_MANIFEST_NAME = "manifest.json"
VECTORS_NAME = "vectors.faiss"
ETL_JOB_SIDECAR = "etl-job.json"


def solution_root(path: str | Path) -> Path:
    return Path(path).resolve()


def kb_dir(root: str | Path) -> Path:
    return solution_root(root) / KB_DIRNAME


def chunks_path(root: str | Path) -> Path:
    return kb_dir(root) / CHUNKS_NAME


def kb_manifest_path(root: str | Path) -> Path:
    return kb_dir(root) / KB_MANIFEST_NAME


def vectors_path(root: str | Path) -> Path:
    return kb_dir(root) / VECTORS_NAME


def etl_job_path(root: str | Path) -> Path:
    return solution_root(root) / ETL_JOB_SIDECAR
