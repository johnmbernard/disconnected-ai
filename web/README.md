# Disconnected AI — web test console

Browser playground for interacting with Disconnected AI while features land.

- **Sample mode (default):** keyword retrieval over a small Raven + climate corpus so the UI works without Ollama/FAISS.
- **Live proxy:** set `DISCONNECTED_AI_API_URL` to a running `python -m disconnected_ai app` node to forward `/api/health` and `/api/chat`.

## Run locally

```bash
npm install
npm run dev
```

Open [http://127.0.0.1:7860](http://127.0.0.1:7860).

## Prefer the Python on-box UI

```bash
python -m disconnected_ai app --port 7860 --no-browser
```

That serves the same interaction model from `disconnected_ai/static/` and uses live RAG when the knowledge base + Ollama are available.
