"""Local async job runner for Synapse ZIM normalize / ETL.

Jobs run in background threads on the connected Synapse node and call the
shared ``etl.zim_normalize`` job (#6). No cloud models or GCP.
"""

from __future__ import annotations

import re
import threading
import traceback
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from disconnected_ai.config import DEFAULT_ZIM_DIR, Settings

JobMode = Literal["normalize", "etl"]
JobStatus = Literal["queued", "running", "succeeded", "failed"]

UPLOAD_DIR = DEFAULT_ZIM_DIR / "uploads"
_SLUG = re.compile(r"[^a-z0-9]+")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def solution_id_from_name(name: str) -> str:
    slug = _SLUG.sub("-", name.strip().lower()).strip("-")
    return slug or "general-knowledge"


@dataclass
class SynapseJob:
    id: str
    status: JobStatus
    mode: JobMode
    zim_path: str
    solution_name: str
    article_limit: int | None
    knowledge_dir: str
    out_dir: str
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

        knowledge_dir = Path(settings.knowledge_dir).resolve()
        job_id = str(uuid.uuid4())
        out_dir = knowledge_dir / "synapse_jobs" / job_id
        now = utc_now()
        job = SynapseJob(
            id=job_id,
            status="queued",
            mode=mode,
            zim_path=str(path),
            solution_name=solution_name.strip() or "General Knowledge",
            article_limit=article_limit,
            knowledge_dir=str(knowledge_dir),
            out_dir=str(out_dir),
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
                key=lambda item: item.created_at,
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
            message="Calling etl zim-normalize…",
        )
        try:
            job = self.get(job_id)
            assert job is not None
            result = self._run_zim_normalize(job, settings)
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

    def _run_zim_normalize(
        self,
        job: SynapseJob,
        settings: Settings,
    ) -> dict[str, Any]:
        """Kick off the shared ETL job (normalize or embed+FAISS)."""
        from etl.zim_normalize import run_zim_normalize

        embed = job.mode == "etl"
        etl_job = run_zim_normalize(
            job.zim_path,
            job.out_dir,
            article_limit=job.article_limit,
            min_chars=1,
            embed=embed,
            chunk_max_words=settings.chunk_max_words,
            embed_model=settings.embed_model,
            ollama_host=settings.ollama_host,
            solution_id=solution_id_from_name(job.solution_name),
        )
        ingest = etl_job.get("ingest") or {}
        return {
            "job": etl_job.get("job"),
            "solution_id": etl_job.get("solution_id"),
            "solution_name": job.solution_name,
            "out": etl_job.get("out"),
            "kb_dir": etl_job.get("kb_dir"),
            "embed": etl_job.get("embed"),
            "chunk_count": ingest.get("chunk_count"),
            "dimensions": ingest.get("dimensions"),
            "embedded": ingest.get("embedded"),
            "artifact_path": str(Path(job.out_dir) / "etl-job.json"),
        }


JOB_MANAGER = JobManager()


def ensure_upload_dir() -> Path:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return UPLOAD_DIR
