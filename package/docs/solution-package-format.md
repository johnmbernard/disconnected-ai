# Solution package format (v1)

Normative contract for Synapse-published offline solutions. Field inference stays **on-device**; packages never embed cloud LLM endpoints.

Shared directory layout (including ETL-owned `kb/`) lives in [`../LAYOUT.md`](../LAYOUT.md). This document defines the **solution-level** contract: root manifest, `model/`, versioning, replace semantics, and how GCP + iOS consume the package.

## Goals

1. One downloadable unit: KB artifacts + on-device model + metadata.
2. Clear **replace** semantics: installing a solution replaces any prior solution on the device (no side-by-side in v1).
3. Stable paths so Synapse publish, GCS object layout, and the iOS installer agree.

## Package identity

| Field | Meaning |
|-------|---------|
| `format_version` | Package contract version (`1` for this document). |
| `name` | Human title (e.g. `General Knowledge`). |
| `slug` | Stable machine id (`^[a-z0-9]+(?:-[a-z0-9]+)*$`). |
| `version` | Semver of **this solution build** (`MAJOR.MINOR.PATCH`). |

`slug` + `version` uniquely identify a published build. Bumping `format_version` is a breaking change to the contract (not the content).

## Root manifest

File: `<solution-root>/manifest.json`  
Schema: [`../schemas/manifest.schema.json`](../schemas/manifest.schema.json)

Required fields:

```json
{
  "format_version": 1,
  "name": "General Knowledge",
  "slug": "general-knowledge",
  "version": "0.1.0",
  "replace_policy": "device_singleton",
  "created_at": "2026-12-02T00:00:00Z",
  "min_app_version": "0.1.0",
  "kb": {
    "path": "kb",
    "files": ["chunks.json", "vectors.faiss", "manifest.json"]
  },
  "model": {
    "path": "model",
    "status": "placeholder",
    "descriptor": "model/model.json",
    "weights": "model/weights.placeholder"
  },
  "files": {
    "kb/chunks.json": { "sha256": "…" },
    "kb/vectors.faiss": { "sha256": "…" },
    "kb/manifest.json": { "sha256": "…" },
    "model/model.json": { "sha256": "…" },
    "model/weights.placeholder": { "sha256": "…" }
  }
}
```

### Replace semantics (`replace_policy`)

v1 value: **`device_singleton`**

| Rule | Behavior |
|------|----------|
| Cardinality | At most **one** active solution on the device. |
| Install | New package **replaces** the previous active solution after successful verify. |
| Wipe | Graceful delete of prior solution files once the new package is activated. |
| Interrupted download | Leave the previous active solution untouched; staged download is discarded or resumed. |
| Same slug, newer version | Treated as replace (upgrade). |
| Different slug | Also replace — v1 does not stack solutions. |

Future policies (not in v1): `side_by_side`, `keep_last_n`.

### `kb` block

Declares the ETL artifact directory. File names are fixed by [`LAYOUT.md`](../LAYOUT.md); packaging does **not** redefine KB schema.

- Always required on disk: `kb/chunks.json`, `kb/manifest.json`
- `kb/vectors.faiss` required when `kb/manifest.json` has `"embedded": true` (publishable offline RAG)
- Optional `files` list must be a subset of that ETL set and include the required pair

### `model` block

| `status` | Meaning |
|----------|---------|
| `placeholder` | Stub weights for install-path testing; runtime may refuse real inference. |
| `ready` | Real on-device weights present (post-v1 or Synapse-supplied stub model). |

`model/model.json` descriptor (minimum):

```json
{
  "format": "placeholder",
  "framework": "none",
  "name": "general-knowledge-stub",
  "version": "0.0.0",
  "notes": "Replace with Core ML / MLX / etc. when Synapse ships on-device weights."
}
```

Allowed future `format` / `framework` values are left open; iOS runtime gates on `status` + `format`.

### Checksums (`files`)

Map of package-relative paths → `{ "sha256": "<hex>" }`. Installer **must** verify every listed file before activation. Root `manifest.json` itself is verified via the enclosing archive digest or a detached publish manifest from the registry API (later).

## Archive + Cloud Store layout (document only)

No GCP provisioning in this task. When Cloud Store exists:

```
gs://<bucket>/solutions/
  index.json                          # registry listing (API may supersede)
  {slug}/
    {version}/
      manifest.json                   # copy of root manifest (listing / signed URL metadata)
      {slug}-{version}.dasol          # zip of solution-root
```

`.dasol` = ZIP with solution-root contents at archive root (`manifest.json`, `kb/`, `model/`).

The **solution registry API** (`registry/`) implements this key layout on a local filesystem store today and exposes list / publish / download-metadata endpoints. A GCS backend stub keeps the same keys for a later plug-in (signed URLs). See [`registry/README.md`](../../registry/README.md).

## iOS installer expectations

1. Download `.dasol` while online via registry download metadata (`GET /api/registry/solutions/{slug}/{version}/download`).
2. Unpack to a **staging** directory (not the active path).
3. Validate root manifest against schema + `format_version`.
4. Verify `files` checksums; confirm `kb/` trio and `model/` paths exist.
5. **Activate**: atomic rename/swap staging → active solution directory.
6. Delete previous active solution (replace).
7. On any failure before activate: keep prior solution; clean staging.

Suggested on-device paths (informative):

```
Application Support/DisconnectedAI/
  active -> solutions/<slug>-<version>/     # symlink or pointer file
  solutions/
    <slug>-<version>/
      manifest.json
      kb/…
      model/…
  staging/
    <download-id>/
```

## Compatibility with desktop KB

Desktop `KnowledgeStore` already uses `chunks.json` + `vectors.faiss` + `manifest.json` under a knowledge dir. ETL’s `kb/` is that same trio. Desktop may continue pointing `--knowledge-dir` at an unpacked `…/kb` for continuity testing.

## Non-goals (v1)

- Signed updates / code signing of model weights (track later).
- Multi-solution install.
- Redefining ETL `kb/` record or FAISS layout.
- Cloud model URLs or remote inference config inside the package.
