"""FastAPI routes for the solution registry."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from disconnected_ai_registry.gcs import GcsNotConfiguredError
from disconnected_ai_registry.service import RegistryService
from disconnected_ai_registry.store import SolutionStore, get_store


class PublishPathRequest(BaseModel):
    """Synapse-local publish: path to a validated package directory on the node."""

    path: str = Field(..., min_length=1, description="Absolute or relative package root")
    check_checksums: bool = True


def _public_base_url(request: Request) -> str:
    # Prefer explicit public URL (LAN / reverse proxy); else derive from request.
    env = os.environ.get("DISCONNECTED_REGISTRY_PUBLIC_URL", "").strip()
    if env:
        return env.rstrip("/")
    return str(request.base_url).rstrip("/")


def _service(request: Request) -> RegistryService:
    store: SolutionStore = request.app.state.registry_store
    return RegistryService(store)


def create_registry_router() -> APIRouter:
    router = APIRouter(prefix="/api/registry", tags=["registry"])

    @router.get("/health")
    def registry_health(request: Request) -> dict[str, Any]:
        try:
            return _service(request).health()
        except GcsNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @router.get("/solutions")
    def list_solutions(
        request: Request,
        all_versions: bool = False,
    ) -> dict[str, Any]:
        """
        List published solutions.

        By default returns the latest version per slug. Pass ``all_versions=true``
        for every published build.
        """
        try:
            items = _service(request).list_solutions(latest_only=not all_versions)
        except GcsNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {
            "ok": True,
            "backend": request.app.state.registry_store.backend,
            "count": len(items),
            "solutions": [s.to_dict() for s in items],
        }

    @router.get("/solutions/{slug}")
    def list_slug_versions(slug: str, request: Request) -> dict[str, Any]:
        try:
            items = _service(request).list_versions(slug)
        except GcsNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        if not items:
            raise HTTPException(status_code=404, detail=f"No solutions for slug {slug!r}")
        return {
            "ok": True,
            "slug": slug,
            "count": len(items),
            "versions": [s.to_dict() for s in items],
            "latest": items[0].to_dict(),
        }

    @router.get("/solutions/{slug}/{version}")
    def get_solution(slug: str, version: str, request: Request) -> dict[str, Any]:
        """Download metadata + full root manifest for one published build."""
        try:
            record = _service(request).get(
                slug,
                version,
                public_base_url=_public_base_url(request),
            )
        except GcsNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        if record is None:
            raise HTTPException(
                status_code=404,
                detail=f"Solution {slug}@{version} not found",
            )
        return {"ok": True, "solution": record.to_dict()}

    @router.get("/solutions/{slug}/{version}/download")
    def download_metadata(slug: str, version: str, request: Request) -> dict[str, Any]:
        """
        Thin alias focused on archive fetch info (iOS installer).

        Includes ``archive.url`` (local HTTP path today; signed GCS URL later).
        """
        try:
            record = _service(request).get(
                slug,
                version,
                public_base_url=_public_base_url(request),
            )
        except GcsNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        if record is None:
            raise HTTPException(
                status_code=404,
                detail=f"Solution {slug}@{version} not found",
            )
        return {
            "ok": True,
            "slug": record.slug,
            "version": record.version,
            "name": record.name,
            "replace_policy": record.replace_policy,
            "manifest": record.manifest,
            "archive": record.archive.to_dict(),
        }

    @router.get("/solutions/{slug}/{version}/archive")
    def download_archive(slug: str, version: str, request: Request) -> StreamingResponse:
        store: SolutionStore = request.app.state.registry_store
        try:
            handle, filename, size = store.open_archive(slug, version)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except GcsNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

        def _iter():
            try:
                while True:
                    chunk = handle.read(1024 * 1024)
                    if not chunk:
                        break
                    yield chunk
            finally:
                handle.close()

        return StreamingResponse(
            _iter(),
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(size),
            },
        )

    @router.post("/publish")
    def publish_from_path(payload: PublishPathRequest, request: Request) -> dict[str, Any]:
        """Publish a package directory already on the Synapse node."""
        path = Path(payload.path).expanduser()
        if not path.is_dir():
            raise HTTPException(status_code=400, detail=f"Not a package directory: {path}")
        try:
            record = _service(request).publish_package_dir(
                path,
                public_base_url=_public_base_url(request),
                check_checksums=payload.check_checksums,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except GcsNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {"ok": True, "solution": record.to_dict()}

    @router.post("/publish/upload")
    async def publish_upload(
        request: Request,
        file: UploadFile = File(...),
        check_checksums: bool = Form(default=True),
    ) -> dict[str, Any]:
        """Upload a ``.dasol`` archive and register it."""
        suffix = Path(file.filename or "upload.dasol").suffix.lower() or ".dasol"
        if suffix not in {".dasol", ".zip"}:
            raise HTTPException(status_code=400, detail="Upload a .dasol archive")

        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp_path = Path(tmp.name)
            try:
                while True:
                    chunk = await file.read(1024 * 1024)
                    if not chunk:
                        break
                    tmp.write(chunk)
            finally:
                await file.close()

        try:
            if tmp_path.stat().st_size == 0:
                raise HTTPException(status_code=400, detail="Empty upload rejected")
            record = _service(request).publish_dasol(
                tmp_path,
                public_base_url=_public_base_url(request),
                check_checksums=check_checksums,
            )
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except GcsNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        finally:
            tmp_path.unlink(missing_ok=True)

        return {"ok": True, "solution": record.to_dict()}

    return router


def attach_registry(app: Any, store: SolutionStore | None = None) -> SolutionStore:
    """Mount registry routes and bind ``app.state.registry_store``."""
    resolved = store or get_store()
    app.state.registry_store = resolved
    app.include_router(create_registry_router())
    return resolved
