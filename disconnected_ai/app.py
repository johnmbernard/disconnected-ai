"""Local web app for Disconnected AI (offline chat UI + Synapse admin)."""

from __future__ import annotations

import json
import os
import re
import shutil
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from disconnected_ai import __version__
from disconnected_ai.config import DEFAULT_KNOWLEDGE_DIR, DEFAULT_SETTINGS, Settings
from disconnected_ai.demo import DEMO_CHUNKS, answer_demo
from disconnected_ai.jobs import JOB_MANAGER, JobMode, ensure_upload_dir
from disconnected_ai.kb_status import sample_snapshot
from disconnected_ai.query import answer_question
from disconnected_ai.zim import archive_summary
from disconnected_ai_registry.api import attach_registry
from disconnected_ai_registry.store import SolutionStore, get_store


STATIC_DIR = Path(__file__).resolve().parent / "static"
_SAFE_ZIM_NAME = re.compile(r"[^A-Za-z0-9._-]+")


def _demo_forced() -> bool:
    return os.environ.get("DISCONNECTED_DEMO", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _kb_ready(cfg: Settings) -> bool:
    return cfg.metadata_path.is_file() and cfg.faiss_path.is_file()


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    top_k: int | None = Field(default=None, ge=1, le=20)

    def cleaned_question(self) -> str:
        return self.question.strip()


class SynapseJobRequest(BaseModel):
    zim_path: str = Field(..., min_length=1)
    solution_name: str = Field(default="General Knowledge", max_length=200)
    article_limit: int | None = Field(default=50, ge=1, le=50_000)
    mode: Literal["normalize", "etl"] = "normalize"


def _safe_zim_filename(name: str) -> str:
    base = Path(name or "upload.zim").name
    cleaned = _SAFE_ZIM_NAME.sub("_", base).strip("._") or "upload.zim"
    if not cleaned.lower().endswith(".zim"):
        cleaned = f"{cleaned}.zim"
    return cleaned


def settings_from_env() -> Settings:
    return Settings(
        embed_model=os.environ.get(
            "DISCONNECTED_EMBED_MODEL", DEFAULT_SETTINGS.embed_model
        ),
        chat_model=os.environ.get(
            "DISCONNECTED_CHAT_MODEL", DEFAULT_SETTINGS.chat_model
        ),
        ollama_host=os.environ.get(
            "DISCONNECTED_OLLAMA_HOST", DEFAULT_SETTINGS.ollama_host
        ),
        chunk_max_words=int(
            os.environ.get(
                "DISCONNECTED_CHUNK_MAX_WORDS", DEFAULT_SETTINGS.chunk_max_words
            )
        ),
        top_k=int(os.environ.get("DISCONNECTED_TOP_K", DEFAULT_SETTINGS.top_k)),
        knowledge_dir=Path(
            os.environ.get("DISCONNECTED_KNOWLEDGE_DIR", str(DEFAULT_KNOWLEDGE_DIR))
        ),
    )


def create_app(
    settings: Settings | None = None,
    *,
    registry_store: SolutionStore | None = None,
) -> FastAPI:
    runtime = settings or settings_from_env()
    store = registry_store or get_store()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = runtime
        app.state.registry_store = store
        yield

    app = FastAPI(
        title="Disconnected AI",
        version=__version__,
        lifespan=lifespan,
    )
    # Also set immediately so TestClient / early requests always see config.
    app.state.settings = runtime
    attach_registry(app, store)

    # Allow the iOS simulator / LAN clients to reach the node API.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    async def health(request: Request) -> dict[str, Any]:
        cfg: Settings = request.app.state.settings
        ollama_ok = False
        models: list[str] = []
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                response = await client.get(f"{cfg.ollama_host.rstrip('/')}/api/tags")
                response.raise_for_status()
                payload = response.json()
                models = [item.get("name", "") for item in payload.get("models", [])]
                ollama_ok = True
        except Exception:
            ollama_ok = False

        kb_ready = _kb_ready(cfg)
        demo = _demo_forced() or not (ollama_ok and kb_ready)
        manifest: dict[str, Any] | None = None
        if cfg.manifest_path.is_file():
            try:
                manifest = json.loads(cfg.manifest_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                manifest = None

        sample_meta = sample_snapshot(
            knowledge_dir=cfg.knowledge_dir,
            chunks=DEMO_CHUNKS,
        )
        using_sample_kb = demo and not kb_ready

        return {
            "ok": True if demo else (ollama_ok and kb_ready),
            "version": __version__,
            "mode": "sample" if demo else "live",
            "ollama": {"ok": ollama_ok, "host": cfg.ollama_host, "models": models},
            "knowledge": {
                "ready": kb_ready or demo,
                "dir": str(cfg.knowledge_dir),
                "chunk_count": (
                    sample_meta.chunk_count
                    if using_sample_kb
                    else (manifest or {}).get("chunk_count")
                ),
                "source_type": (
                    "sample"
                    if using_sample_kb
                    else (manifest or {}).get("source_type")
                ),
                "source_path": (
                    sample_meta.source_paths
                    if using_sample_kb
                    else (
                        (manifest or {}).get("source_path")
                        or (manifest or {}).get("source_paths")
                    )
                ),
                "titles": sample_meta.titles if using_sample_kb else None,
                "embed_model": cfg.embed_model,
                "chat_model": "sample-extractive" if demo else cfg.chat_model,
            },
        }

    @app.post("/api/chat")
    async def chat(payload: ChatRequest, request: Request) -> JSONResponse:
        cfg: Settings = request.app.state.settings
        question = payload.cleaned_question()
        if not question:
            raise HTTPException(status_code=422, detail="Question is required.")

        top_k = payload.top_k
        use_demo = _demo_forced() or not _kb_ready(cfg)

        if use_demo:
            result = answer_demo(question, top_k=top_k or cfg.top_k)
            return JSONResponse(
                {
                    "question": result.question,
                    "answer": result.answer,
                    "mode": "sample",
                    "sources": [
                        {
                            "score": hit.score,
                            "title": hit.record.title,
                            "path": hit.record.path,
                            "source": hit.record.source,
                            "text": hit.record.text,
                            "chunk_index": hit.record.chunk_index,
                        }
                        for hit in result.hits
                    ],
                }
            )

        try:
            result = answer_question(
                question,
                settings=cfg,
                top_k=top_k,
            )
        except Exception as exc:  # noqa: BLE001 - fall back to sample for field UI
            # If Ollama/embeddings fail but a KB exists, still keep the console usable.
            demo = answer_demo(question, top_k=top_k or cfg.top_k)
            return JSONResponse(
                {
                    "question": demo.question,
                    "answer": (
                        f"{demo.answer}\n\n"
                        f"(Live RAG unavailable: {exc})"
                    ),
                    "mode": "sample",
                    "sources": [
                        {
                            "score": hit.score,
                            "title": hit.record.title,
                            "path": hit.record.path,
                            "source": hit.record.source,
                            "text": hit.record.text,
                            "chunk_index": hit.record.chunk_index,
                        }
                        for hit in demo.hits
                    ],
                }
            )

        return JSONResponse(
            {
                "question": result.question,
                "answer": result.answer,
                "mode": "live",
                "sources": [
                    {
                        "score": hit.score,
                        "title": hit.record.title,
                        "path": hit.record.path,
                        "source": hit.record.source,
                        "text": hit.record.text,
                        "chunk_index": hit.record.chunk_index,
                    }
                    for hit in result.hits
                ],
            }
        )

    @app.get("/")
    async def index() -> FileResponse:
        index_path = STATIC_DIR / "index.html"
        if not index_path.is_file():
            raise HTTPException(status_code=500, detail="Frontend is missing.")
        return FileResponse(index_path)

    @app.get("/synapse")
    async def synapse_admin() -> FileResponse:
        """Connected Synapse admin: ZIM upload + normalize/ETL kickoff."""
        page = STATIC_DIR / "synapse.html"
        if not page.is_file():
            raise HTTPException(status_code=500, detail="Synapse admin UI is missing.")
        return FileResponse(page)

    @app.post("/api/synapse/upload")
    async def synapse_upload(file: UploadFile = File(...)) -> dict[str, Any]:
        filename = _safe_zim_filename(file.filename or "")
        if not filename.lower().endswith(".zim"):
            raise HTTPException(status_code=400, detail="Upload a .zim archive.")

        upload_dir = ensure_upload_dir()
        dest = upload_dir / filename
        # Avoid clobbering: suffix with counter if needed.
        if dest.exists():
            stem = dest.stem
            for index in range(1, 10_000):
                candidate = upload_dir / f"{stem}-{index}.zim"
                if not candidate.exists():
                    dest = candidate
                    break

        try:
            with dest.open("wb") as handle:
                shutil.copyfileobj(file.file, handle)
        finally:
            await file.close()

        if dest.stat().st_size == 0:
            dest.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail="Empty upload rejected.")

        try:
            summary = archive_summary(dest)
        except Exception as exc:  # noqa: BLE001
            dest.unlink(missing_ok=True)
            raise HTTPException(
                status_code=400,
                detail=f"Not a readable ZIM archive: {exc}",
            ) from exc

        return {
            "ok": True,
            "filename": dest.name,
            "path": str(dest.resolve()),
            "size": dest.stat().st_size,
            "zim": summary,
        }

    @app.post("/api/synapse/jobs")
    async def synapse_create_job(
        payload: SynapseJobRequest,
        request: Request,
    ) -> dict[str, Any]:
        cfg: Settings = request.app.state.settings
        mode: JobMode = payload.mode
        try:
            job = JOB_MANAGER.create(
                zim_path=payload.zim_path,
                settings=cfg,
                mode=mode,
                solution_name=payload.solution_name,
                article_limit=payload.article_limit,
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return job.to_dict()

    @app.get("/api/synapse/jobs")
    async def synapse_list_jobs() -> dict[str, Any]:
        return {"jobs": [job.to_dict() for job in JOB_MANAGER.list_jobs()]}

    @app.get("/api/synapse/jobs/{job_id}")
    async def synapse_get_job(job_id: str) -> dict[str, Any]:
        job = JOB_MANAGER.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found.")
        return job.to_dict()

    if STATIC_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    return app


app = create_app()


def run_app(
    *,
    host: str = "127.0.0.1",
    port: int = 7860,
    settings: Settings | None = None,
    open_browser: bool = True,
) -> None:
    """Launch the local app server (used by the CLI)."""
    import threading
    import time
    import webbrowser

    import uvicorn

    application = create_app(settings)
    url = f"http://{host}:{port}"
    print(f"Disconnected AI app → {url}")
    print("Press Ctrl+C to stop.")

    if open_browser:
        def _open() -> None:
            time.sleep(0.8)
            webbrowser.open(url)

        threading.Thread(target=_open, daemon=True).start()

    uvicorn.run(application, host=host, port=port, reload=False, log_level="info")
