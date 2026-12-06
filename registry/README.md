# Solution registry API (v1)

List, publish, and download **solution packages** for Disconnected AI. Synapse writes here after packaging; iOS reads while online.

No GCP provisioning. No cloud models. Field inference stays on-device inside the package.

## Design

| Piece | Role |
|-------|------|
| `SolutionStore` | Pluggable object store (Cloud Store–shaped keys) |
| `LocalSolutionStore` | Default: `{root}/solutions/{slug}/{version}/…` |
| `GcsSolutionStore` | Stub documenting signed-URL plug-in (raises until wired) |
| HTTP API | `/api/registry/…` mounted on the node app or standalone |

Object layout matches [`package/docs/solution-package-format.md`](../package/docs/solution-package-format.md):

```
solutions/
  index.json
  {slug}/{version}/manifest.json
  {slug}/{version}/{slug}-{version}.dasol
  {slug}/{version}/publish.json
```

## HTTP API

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/registry/health` | Backend + count |
| `GET` | `/api/registry/solutions` | List (latest per slug; `?all_versions=true` for all) |
| `GET` | `/api/registry/solutions/{slug}` | Versions for one slug |
| `GET` | `/api/registry/solutions/{slug}/{version}` | Full record + download metadata |
| `GET` | `/api/registry/solutions/{slug}/{version}/download` | Installer-focused download metadata |
| `GET` | `/api/registry/solutions/{slug}/{version}/archive` | Stream `.dasol` (local backend) |
| `POST` | `/api/registry/publish` | JSON `{ "path": "<package-dir>" }` |
| `POST` | `/api/registry/publish/upload` | Multipart `.dasol` upload |

Publish validates with `disconnected_ai_package` before writing the store.

## Try it

From the monorepo root (editable install: `pip install -e .`):

```bash
# Seed the example General Knowledge package into data/registry/
python -m disconnected_ai_registry seed

# Or run the node app (registry mounted automatically) and publish via HTTP:
python -m disconnected_ai app --host 127.0.0.1 --port 7860 --no-browser

curl -s http://127.0.0.1:7860/api/registry/health | python -m json.tool

curl -s -X POST http://127.0.0.1:7860/api/registry/publish \
  -H 'Content-Type: application/json' \
  -d '{"path":"package/examples/general-knowledge-0.1.0"}' | python -m json.tool

curl -s http://127.0.0.1:7860/api/registry/solutions | python -m json.tool

curl -s http://127.0.0.1:7860/api/registry/solutions/general-knowledge/0.1.0/download \
  | python -m json.tool

curl -OJ http://127.0.0.1:7860/api/registry/solutions/general-knowledge/0.1.0/archive
```

Standalone registry (port 7870):

```bash
python -m disconnected_ai_registry serve --seed --port 7870
```

## Environment

| Variable | Meaning |
|----------|---------|
| `DISCONNECTED_REGISTRY_ROOT` | Local store root (default `data/registry` in-repo) |
| `DISCONNECTED_REGISTRY_BACKEND` | `local` (default) or `gcs` (stub) |
| `DISCONNECTED_REGISTRY_PUBLIC_URL` | Base URL embedded in download links |
| `DISCONNECTED_GCS_BUCKET` | Required only when backend=`gcs` (not implemented yet) |

## GCP later

Set `DISCONNECTED_REGISTRY_BACKEND=gcs` and implement uploads / signed GET URLs in `gcs.py` after the paced GCP MCP auth walkthrough. Key layout stays the same so iOS keeps consuming `/download` metadata (`archive.url` + `archive.sha256`).
