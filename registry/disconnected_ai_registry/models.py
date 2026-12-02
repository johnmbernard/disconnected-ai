"""Registry DTOs aligned with package format v1."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal


BackendKind = Literal["local", "gcs"]


@dataclass
class DownloadInfo:
    """How a client fetches the ``.dasol`` archive.

    Local backend: ``url`` is an HTTP path on this registry API.
    GCS backend (later): ``url`` is a signed object URL; ``backend`` is ``gcs``.
    """

    filename: str
    sha256: str
    size_bytes: int
    url: str
    backend: BackendKind = "local"
    expires_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RegistryRecord:
    """Published solution entry: package root manifest + archive metadata."""

    slug: str
    version: str
    name: str
    replace_policy: str
    published_at: str
    manifest: dict[str, Any]
    archive: DownloadInfo
    description: str | None = None
    min_app_version: str | None = None
    model_status: str | None = None
    source: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        return payload

    def summary(self) -> SolutionSummary:
        return SolutionSummary(
            slug=self.slug,
            version=self.version,
            name=self.name,
            replace_policy=self.replace_policy,
            published_at=self.published_at,
            description=self.description,
            min_app_version=self.min_app_version,
            model_status=self.model_status,
            archive_sha256=self.archive.sha256,
            archive_size_bytes=self.archive.size_bytes,
            archive_filename=self.archive.filename,
        )


@dataclass
class SolutionSummary:
    """Listing row for iOS / Synapse (no full checksum map)."""

    slug: str
    version: str
    name: str
    replace_policy: str
    published_at: str
    description: str | None = None
    min_app_version: str | None = None
    model_status: str | None = None
    archive_sha256: str | None = None
    archive_size_bytes: int | None = None
    archive_filename: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class IndexDocument:
    """``solutions/index.json`` — mirrors documented Cloud Store layout."""

    format_version: int = 1
    updated_at: str = ""
    solutions: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
