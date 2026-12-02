# Solution package format (v1)

Versioned offline **solution** bundles for Disconnected AI: knowledge-base artifacts plus an on-device model (placeholder in v1), described by a root manifest.

This directory owns the **contract** Synapse publishers write and the iOS installer consumes. It does not provision GCP or ship cloud models.

**Ownership:** ETL owns `kb/` (`chunks.json`, `manifest.json`, and `vectors.faiss` when embed ran). Package format owns root `manifest.json` and `model/`. See [`LAYOUT.md`](LAYOUT.md) — extend that contract; do not redefine `kb/`.

| Path | Role |
|------|------|
| [`LAYOUT.md`](LAYOUT.md) | Shared on-disk tree (ETL `kb/` + package `model/` / root manifest) |
| [`docs/solution-package-format.md`](docs/solution-package-format.md) | Normative format + replace semantics + GCP/iOS layout |
| [`schemas/manifest.schema.json`](schemas/manifest.schema.json) | JSON Schema for root `manifest.json` |
| [`disconnected_ai_package/`](disconnected_ai_package/) | Validator / scaffold stubs (stdlib only) |
| [`examples/general-knowledge-0.1.0/`](examples/general-knowledge-0.1.0/) | Minimal fixture package |
| [`../tests/test_package_format.py`](../tests/test_package_format.py) | Contract tests |

## Quick validate

From the repo root (editable install optional):

```bash
python -m disconnected_ai_package validate package/examples/general-knowledge-0.1.0
```

Or with `PYTHONPATH=package`:

```bash
PYTHONPATH=package python -m disconnected_ai_package validate package/examples/general-knowledge-0.1.0
```

## Scaffold a stub package

```bash
PYTHONPATH=package python -m disconnected_ai_package scaffold \
  --name "General Knowledge" \
  --slug general-knowledge \
  --version 0.1.0 \
  --out /tmp/general-knowledge-0.1.0
```
