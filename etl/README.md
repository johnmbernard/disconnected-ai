# ETL (Synapse, local/offline)

v1 job: **ZIM normalize** — map/normalize a Kiwix `.zim` into chunked KB
artifacts under the shared solution package layout. Wraps the existing
`disconnected_ai.ingest` pipeline. No GCP.

## Layout

See [`../package/LAYOUT.md`](../package/LAYOUT.md). This job writes:

```
<out>/
  etl-job.json          # job telemetry sidecar
  kb/
    chunks.json
    manifest.json
    vectors.faiss       # only with --embed
```

## Run (normalize + chunk, no Ollama)

```bash
# from repo root, after: pip install -e .
python -m etl zim-normalize \
  --zim data/zim/small.zim \
  --out /tmp/general-knowledge \
  --solution-id general-knowledge \
  --min-chars 1
```

## Run (full embed + FAISS, local Ollama)

```bash
ollama pull nomic-embed-text

python -m etl zim-normalize \
  --zim data/zim/wikipedia_en_climate-change_mini.zim \
  --out /tmp/general-knowledge \
  --article-limit 50 \
  --embed
```

Demo ZIM download (online step only):

```bash
./scripts/download_demo_zim.sh
```

## Stubs (later dump path)

```bash
python -m etl stubs
```

NiFi / Spark modules under `etl/stubs/` are placeholders for dump-based ETL
after the ZIM path ships end-to-end. They raise `NotImplementedError` if called.

## Equivalent legacy CLI

The node CLI still works for ad-hoc ingest into `knowledge/kiwix`:

```bash
python -m disconnected_ai ingest --zim data/zim/small.zim --knowledge-dir knowledge/kiwix
```

Prefer `python -m etl zim-normalize` when producing solution-package shaped
outputs for packaging / iOS.
