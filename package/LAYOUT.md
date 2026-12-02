# Solution package layout (shared conventions)

Synapse solution packages are versioned directories (later: archives) that iOS
downloads while online and installs offline. **GCP publish is out of scope here** —
this file only locks the on-disk layout so ETL and package-format work can land
in parallel.

Normative package-format details (root manifest schema, replace semantics,
checksums, `.dasol` archive, iOS install flow): [`docs/solution-package-format.md`](docs/solution-package-format.md).

## Directory contract

```
<solution-root>/
  manifest.json          # Solution metadata (package-format owns schema)
  kb/                    # Knowledge artifacts (ETL ZIM normalize writes here)
    chunks.json          # list[ChunkRecord] — required after normalize
    manifest.json        # KB/ingest manifest — required after normalize
    vectors.faiss        # FAISS IndexFlatIP — present when embed stage ran
  model/                 # On-device model bits (package-format / training)
    model.json           # model descriptor (package-format)
    weights.placeholder  # v1 stub weights; real Core ML / MLX / etc. later
  runtime/               # Optional runtime helpers (package-format)
  etl-job.json           # Optional ETL telemetry sidecar (not part of publish contract)
```

## Ownership

| Path | Writer | Notes |
|------|--------|-------|
| `kb/` | `etl` ZIM normalize job | Wraps `disconnected_ai.ingest`. **Do not redefine** from package-format. |
| `manifest.json` (root) | package format | Name, version, replace semantics, checksums |
| `model/` | package format / Synapse train | Placeholder OK in v1 |
| `runtime/` | package format | Optional |
| `etl-job.json` | `etl` | Build-time sidecar; strip or ignore on publish |

## KB artifact fields

`kb/chunks.json` entries match `disconnected_ai.store.ChunkRecord`:

- `id`, `text`, `source`, `title`, `path`, `chunk_index`

`kb/manifest.json` always includes at least:

- `created_at`, `chunk_count`, `chunk_max_words`, `source_type`
- `embedded` (`true` when `vectors.faiss` was written)
- For ZIM: `source_path`, `articles_ingested`, `zim` archive summary

Package tooling treats `kb/` as a sealed artifact tree: verify presence and
checksums; do not rewrite ETL fields. `vectors.faiss` is required for a
**publishable** offline RAG package (`embedded: true`); normalize-only trees
may omit it until the embed stage runs.

## ETL output root

The normalize job treats `--out <dir>` as a **solution-root** and writes only
under `<dir>/kb/` (plus a small `etl-job.json` sidecar for job telemetry).
It does not invent the solution-level `manifest.json` schema — that belongs to
the package-format workstream.

## Package-format extensions

- Root `manifest.json` schema: [`schemas/manifest.schema.json`](schemas/manifest.schema.json)
- Validator / scaffold: `python -m disconnected_ai_package …`
- Published blob (when Cloud Store exists): `{slug}-{version}.dasol` (ZIP of
  solution-root with `manifest.json`, `kb/`, `model/` at archive root;
  `etl-job.json` should not be required in the archive)
