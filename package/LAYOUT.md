# Solution package layout (shared conventions)

Synapse solution packages are versioned directories (later: archives) that iOS
downloads while online and installs offline. **GCP publish is out of scope here** —
this file only locks the on-disk layout so ETL and package-format work can land
in parallel.

## Directory contract

```
<solution-root>/
  manifest.json          # Solution metadata (package-format owns schema)
  kb/                    # Knowledge artifacts (ETL ZIM normalize writes here)
    chunks.json          # list[ChunkRecord] — required after normalize
    manifest.json        # KB/ingest manifest — required after normalize
    vectors.faiss        # FAISS IndexFlatIP — present when embed stage ran
  model/                 # On-device model bits (package-format / training)
  runtime/               # Optional runtime helpers (package-format)
```

## Ownership

| Path | Writer | Notes |
|------|--------|-------|
| `kb/` | `etl` ZIM normalize job | Wraps `disconnected_ai.ingest` |
| `manifest.json` (root) | package format | Name, version, replace semantics |
| `model/` | package format / Synapse train | Placeholder OK in v1 |
| `runtime/` | package format | Optional |

## KB artifact fields

`kb/chunks.json` entries match `disconnected_ai.store.ChunkRecord`:

- `id`, `text`, `source`, `title`, `path`, `chunk_index`

`kb/manifest.json` always includes at least:

- `created_at`, `chunk_count`, `chunk_max_words`, `source_type`
- `embedded` (`true` when `vectors.faiss` was written)
- For ZIM: `source_path`, `articles_ingested`, `zim` archive summary

## ETL output root

The normalize job treats `--out <dir>` as a **solution-root** and writes only
under `<dir>/kb/` (plus a small `etl-job.json` sidecar for job telemetry).
It does not invent the solution-level `manifest.json` schema — that belongs to
the package-format workstream.
