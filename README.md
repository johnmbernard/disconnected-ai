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

## Kiwix PoC v1

What works today:

- Ingest **Kiwix `.zim`** files (HTML → plain text → chunks)
- Ingest plain `.txt` / `.md` documents (same pipeline)
- Embed with **Ollama** (`nomic-embed-text` by default)
- Exact cosine search via **FAISS** `IndexFlatIP`
- Query with a local chat model (`qwen3:4b` by default)
- CLI: `zim-info`, `ingest`, `ask`, `status`

### Layout

```
disconnected_ai/     # package (ingest, zim, rag, cli)
documents/           # sample plain-text corpora
data/zim/            # local ZIM archives (gitignored except fixtures)
knowledge/           # generated indexes (gitignored)
legacy/              # original exploratory scripts
tests/
```

### Prerequisites

1. Python 3.10+
2. [Ollama](https://ollama.com) running locally
3. Models pulled once while online:

```bash
ollama pull nomic-embed-text
ollama pull qwen3:4b
```

### Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

### Download a ZIM (online step)

Small demo topic pack (~12 MB):

```bash
mkdir -p data/zim
curl -L -o data/zim/wikipedia_en_climate-change_mini.zim \
  https://download.kiwix.org/zim/wikipedia/wikipedia_en_climate-change_mini_2026-10.zim
```

Larger general knowledge options live at [download.kiwix.org/zim](https://download.kiwix.org/zim/) (`mini` / `nopic` / `maxi`).

### Build the knowledge base

```bash
# Inspect archive
python -m disconnected_ai zim-info data/zim/wikipedia_en_climate-change_mini.zim

# Smoke test: first 50 articles
python -m disconnected_ai ingest \
  --zim data/zim/wikipedia_en_climate-change_mini.zim \
  --article-limit 50 \
  --knowledge-dir knowledge/kiwix

# Full mini pack (thousands of articles — slower embed pass)
python -m disconnected_ai ingest \
  --zim data/zim/wikipedia_en_climate-change_mini.zim \
  --knowledge-dir knowledge/kiwix
```

Plain text (no ZIM):

```bash
python -m disconnected_ai ingest --text knowledge/test.txt documents/federalist_papers.txt \
  --knowledge-dir knowledge/text_demo
```

### Ask questions (offline)

```bash
python -m disconnected_ai ask \
  --knowledge-dir knowledge/kiwix \
  "What is a 100-year flood?"
```

### Hardware notes

Designed for a portable node: local Ollama + FAISS on CPU is enough for the Kiwix PoC. Prefer `mini` / `nopic` ZIMs and smaller chat models (`qwen3:4b`, `llama3.2:3b`) when disk and RAM are backpack-constrained.

## Development

```bash
pip install pytest
pytest -q
```

Legacy single-file experiments that led to this PoC live under `legacy/`.
