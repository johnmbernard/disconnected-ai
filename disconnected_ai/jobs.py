"""Local async job runner for Synapse ZIM normalize / ETL.

Jobs run in background threads on the connected Synapse node. No cloud
models or GCP — normalize extracts/chunks locally; ETL wraps ingest_zim.
"""

from __future__ import annotations

import json
import threading
import traceback
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from disconnected_ai.chunking import chunk_text
from disconnected_ai.config import DEFAULT_ZIM_DIR, Settings
from disconnected_ai.zim import archive_summary, iter_articles

JobMode = Literal["normalize", "etl"]
JobStatus = Literal["queued", "running", "succeeded", "failed"]

UPLOAD_DIR = DEFAULT_ZIM_DIR / "uploads"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class SynapseJob:
    id: str
    status: JobStatus
    mode: JobMode
    zim_path: str
    solution_name: str
    article_limit: int | None
    knowledge_dir: str
    created_at: str
    updated_at: str
    message: str = ""
    error: str | None = None
    result: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class JobManager:
    """In-memory job registry with background workers (single-node Synapse)."""

    def __init__(self) -> None:
        self._jobs: dict[str, SynapseJob] = {}
        self._lock = threading.Lock()

    def create(
        self,
        *,
        zim_path: str | Path,
        settings: Settings,
        mode: JobMode = "normalize",
        solution_name: str = "General Knowledge",
        article_limit: int | None = 50,
    ) -> SynapseJob:
        path = Path(zim_path).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"ZIM not found: {path}")
        if path.suffix.lower() != ".zim":
            raise ValueError("Only .zim archives are supported.")

        now = utc_now()
        job = SynapseJob(
            id=str(uuid.uuid4()),
            status="queued",
            mode=mode,
            zim_path=str(path),
            solution_name=solution_name.strip() or "General Knowledge",
            article_limit=article_limit,
            knowledge_dir=str(Path(settings.knowledge_dir).resolve()),
            created_at=now,
            updated_at=now,
            message="Queued for Synapse normalize/ETL",
        )
        with self._lock:
            self._jobs[job.id] = job

        worker = threading.Thread(
            target=self._run,
            args=(job.id, settings),
            name=f"synapse-job-{job.id[:8]}",
            daemon=True,
        )
        worker.start()
        return job

    def get(self, job_id: str) -> SynapseJob | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list_jobs(self, *, limit: int = 50) -> list[SynapseJob]:
        with self._lock:
            jobs = sorted(
                self._jobs.values(),
                key=lambda job: job.created_at,
                reverse=True,
            )
            return jobs[:limit]

    def _update(self, job_id: str, **fields: Any) -> None:
        with self._lock:
            job = self._jobs[job_id]
            for key, value in fields.items():
                setattr(job, key, value)
            job.updated_at = utc_now()

    def _run(self, job_id: str, settings: Settings) -> None:
        self._update(
            job_id,
            status="running",
            message="Normalize/ETL started",
        )
        try:
            job = self.get(job_id)
            assert job is not None
            if job.mode == "etl":
                result = self._run_etl(job, settings)
            else:
                result = self._run_normalize(job, settings)
            self._update(
                job_id,
                status="succeeded",
                message="Completed",
                result=result,
                error=None,
            )
        except Exception as exc:  # noqa: BLE001 - surface to admin UI
            self._update(
                job_id,
                status="failed",
                message="Job failed",
                error=f"{exc}\n{traceback.format_exc(limit=4)}",
            )

    def _run_normalize(self, job: SynapseJob, settings: Settings) -> dict[str, Any]:
        """Extract + chunk without embeddings (local stub for connected admin)."""
        zim_path = Path(job.zim_path)
        summary = archive_summary(zim_path)
        docs: list[dict[str, Any]] = []
        chunk_count = 0
        for article in iter_articles(
            zim_path,
            limit=job.article_limit,
            min_chars=1,
        ):
            pieces = chunk_text(article.text, max_words=settings.chunk_max_words)
            chunk_count += len(pieces)
            docs.append(
                {
                    "title": article.title,
                    "path": article.path,
                    "chars": len(article.text),
                    "chunks": len(pieces),
                }
            )

        out_dir = Path(job.knowledge_dir) / "synapse_jobs" / job.id
        out_dir.mkdir(parents=True, exist_ok=True)
        artifact = {
            "job_id": job.id,
            "mode": "normalize",
            "solution_name": job.solution_name,
            "source_type": "zim",
            "source_path": str(zim_path),
            "article_limit": job.article_limit,
            "articles_extracted": len(docs),
            "chunk_count": chunk_count,
            "chunk_max_words": settings.chunk_max_words,
            "zim": summary,
            "articles": docs,
            "created_at": utc_now(),
        }
        artifact_path = out_dir / "normalize.json"
        artifact_path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
        return {
            "artifact_path": str(artifact_path),
            "articles_extracted": len(docs),
            "chunk_count": chunk_count,
            "zim": summary,
        }

    def _run_etl(self, job: SynapseJob, settings: Settings) -> dict[str, Any]:
        """Full local ETL: normalize path wrapped through ingest_zim → FAISS."""
        from disconnected_ai.ingest import ingest_zim

        summary = ingest_zim(
            job.zim_path,
            settings=settings,
            article_limit=job.article_limit,
            min_chars=1,
        )
        return {
            "knowledge_dir": summary.get("knowledge_dir"),
            "chunk_count": summary.get("chunk_count"),
            "dimensions": summary.get("dimensions"),
            "manifest": summary.get("manifest"),
            "solution_name": job.solution_name,
        }


JOB_MANAGER = JobManager()


def ensure_upload_dir() -> Path:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return UPLOAD_DIR
