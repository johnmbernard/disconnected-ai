# Legacy scripts

Exploratory scripts from the first Disconnected AI spike:

- `embedding_test.py` — cosine similarity sanity check for `nomic-embed-text`
- `ingest.py` / `build_faiss.py` — embed Project Raven notes into JSON + FAISS
- `chunker.py` — paragraph chunker exercised on the Federalist Papers
- `main.py` — first end-to-end RAG ask loop

The packaged CLI under `disconnected_ai/` replaces this flow for Kiwix PoC v1.
