# Disconnected AI

Offline AI for **DDIL** environments (Denied, Disrupted, Intermittent, Limited connectivity). Build a knowledge base while connected, then run specialized local agents on portable hardware that fits in a backpack.

## Vision

| Branch | Purpose | Knowledge source |
|--------|---------|------------------|
| **Kiwix (this PoC)** | General offline knowledge Q&A | Kiwix / openZIM archives (Wikipedia, etc.) |
| SIGINT (future) | RF / signals workflows | Open-source RF datasets |
| PenTest / Red Team (future) | Exercise support | Curated offensive-security corpora |

Connected phase: ingest → chunk → embed → FAISS index.  
Disconnected phase: retrieve top-k chunks → answer with a local Ollama model (RAG).

## Architecture (v1 direction)

```
Synapse (online)  →  package (.dasol)  →  GCP Cloud Store (later)
                                              │
iPhone (online)   ←── download / replace ─────┘
iPhone (offline)  →  local KB + on-device model  (no cloud LLM at query time)
```

Desktop / backpack node remains for local RAG testing (Ollama + FAISS + FastAPI).

- **iOS shell:** [`ios/`](ios/README.md) — catalog, download/replace install, offline chat stub (App Store / TestFlight path)
- **Node API:** `python -m disconnected_ai app` (on-box browser UI + LAN API)
- **Hosted console:** [`web/`](web/) Next.js playground (sample knowledge, optional live-node proxy)
- **CLI:** ingest / ask / status on the node itself

## What works today

- Ingest **Kiwix `.zim`** files (HTML → plain text → chunks)
- Ingest plain `.txt` / `.md` documents (same pipeline)
- Embed with **Ollama** (`nomic-embed-text` by default)
- Exact cosine search via **FAISS** `IndexFlatIP`
- Query with a local chat model (`qwen3:4b` by default)
- CLI: `zim-info`, `ingest`, `ask`, `status`, `app`
- **iOS app shell** with mock registry, download/replace scaffolding, offline chat stub

### Layout

```
disconnected_ai/     # Python package (ingest, zim, rag, API, CLI, static UI)
etl/                 # Synapse ETL jobs (ZIM normalize → package kb/ artifacts)
package/             # Solution package layout + format (LAYOUT, manifest, validator)
registry/            # Solution registry API (list/publish/download; local store → GCS later)
web/                 # Hosted Next.js test console (sample + optional node proxy)
ios/                 # SwiftUI iOS app (XcodeGen)
documents/           # sample plain-text corpora
data/zim/            # local ZIM archives (gitignored except fixtures)
data/registry/       # local Cloud Store mock (gitignored)
knowledge/           # generated indexes (gitignored)
legacy/              # original exploratory scripts
tests/
```

Solution packages (KB + on-device model + root manifest): [`package/`](package/README.md). Shared on-disk layout [`package/LAYOUT.md`](package/LAYOUT.md) — ETL owns `kb/`; package format owns root `manifest.json` and `model/`. Registry API: [`registry/`](registry/README.md).

### Prerequisites

1. Python 3.10+
2. [Ollama](https://ollama.com) running on the node
3. Models pulled once while online:

```bash
ollama pull nomic-embed-text
ollama pull qwen3:4b
```

### Install (node)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

### Download a ZIM (online step)

```bash
./scripts/download_demo_zim.sh
```

Or manually:

```bash
mkdir -p data/zim
curl -L -o data/zim/wikipedia_en_climate-change_mini.zim \
  https://download.kiwix.org/zim/wikipedia/wikipedia_en_climate-change_mini_2026-10.zim
```

### Build the knowledge base

**Synapse ETL job** (preferred for solution packages — writes `<out>/kb/`):

```bash
python -m etl zim-normalize \
  --zim data/zim/wikipedia_en_climate-change_mini.zim \
  --out /tmp/general-knowledge \
  --article-limit 50
# add --embed to also build vectors.faiss via local Ollama
```

See [`etl/README.md`](etl/README.md) and [`package/LAYOUT.md`](package/LAYOUT.md).

**Node CLI** (ad-hoc local index under `knowledge/`):

```bash
python -m disconnected_ai zim-info data/zim/wikipedia_en_climate-change_mini.zim

python -m disconnected_ai ingest \
  --zim data/zim/wikipedia_en_climate-change_mini.zim \
  --article-limit 50 \
  --knowledge-dir knowledge/kiwix
```

### Run the node API + browser console

```bash
# Local browser UI + JSON API for the iOS app
# Without a FAISS index / Ollama, the console falls back to sample knowledge.
python -m disconnected_ai app \
  --host 127.0.0.1 \
  --port 7860 \
  --knowledge-dir knowledge/kiwix \
  --no-browser
```

Open `http://127.0.0.1:7860`. For LAN / iOS clients use `--host 0.0.0.0`.

### Synapse ZIM upload (connected admin)

While Synapse is online, open the admin UI to drop/select a `.zim` and kick off a local normalize or ETL job:

```bash
python -m disconnected_ai app --host 127.0.0.1 --port 7860 --no-browser
```

1. Open **http://127.0.0.1:7860/synapse** (or click **Synapse** in the chat console nav).
2. Drop or select a Kiwix `.zim` (fixture: `data/zim/small.zim`).
3. Keep **Normalize** for extract+chunk without Ollama, or choose **Full ETL** to also embed + FAISS (needs local Ollama).
4. Click **Start job** and watch status poll until `succeeded`.

Jobs call `python -m etl zim-normalize` under the hood and write solution-package shaped output under `<knowledge-dir>/synapse_jobs/<job-id>/` (`etl-job.json` + `kb/`).

API surface: `POST /api/synapse/upload`, `POST /api/synapse/jobs`, `GET /api/synapse/jobs`, `GET /api/synapse/jobs/{id}`.

### Solution registry (list / publish / download)

Local mock of Cloud Store (same object key layout as future GCS). Mounted on the node app:

```bash
# Seed the example package, then query via the running app — or:
python -m disconnected_ai_registry seed
python -m disconnected_ai app --host 127.0.0.1 --port 7860 --no-browser

curl -s http://127.0.0.1:7860/api/registry/solutions | python -m json.tool
curl -s -X POST http://127.0.0.1:7860/api/registry/publish \
  -H 'Content-Type: application/json' \
  -d '{"path":"package/examples/general-knowledge-0.1.0"}' | python -m json.tool
curl -OJ http://127.0.0.1:7860/api/registry/solutions/general-knowledge/0.1.0/archive
```

See [`registry/README.md`](registry/README.md). No GCP provisioning; set `DISCONNECTED_REGISTRY_BACKEND=gcs` only after Cloud Store is wired.

### Hosted web console (`web/`)

```bash
cd web
npm install
npm run dev
```

Uses built-in sample knowledge by default. To proxy at a live backpack node:

```bash
DISCONNECTED_AI_API_URL=http://127.0.0.1:7860 npm run dev
```

### iOS app

See [`ios/README.md`](ios/README.md):

```bash
cd ios
xcodegen generate
open DisconnectedAI.xcodeproj
```

Point the app at `http://<node-lan-ip>:7860`.

### CLI ask (on the node)

```bash
python -m disconnected_ai ask \
  --knowledge-dir knowledge/kiwix \
  "What is a 100-year flood?"
```

### Hardware notes

Designed for a portable node: local Ollama + FAISS on CPU is enough for the Kiwix PoC. Prefer `mini` / `nopic` ZIMs and smaller chat models (`qwen3:4b`, `llama3.2:3b`) when disk and RAM are backpack-constrained. The phone only needs LAN reachability to the node.

## Development

```bash
pip install pytest
pytest -q
```

Legacy single-file experiments that led to this PoC live under `legacy/`.
