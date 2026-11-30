import numpy as np

from disconnected_ai.config import Settings
from disconnected_ai.store import ChunkRecord, KnowledgeStore


def test_build_save_load_search(tmp_path):
    settings = Settings(knowledge_dir=tmp_path / "kb")
    records = [
        ChunkRecord(id=0, text="battery lasts eighteen hours", source="text", title="power"),
        ChunkRecord(id=1, text="activation code is BLUE-742", source="text", title="codes"),
        ChunkRecord(id=2, text="napoleon invaded russia", source="text", title="history"),
    ]
    # Fake orthogonal-ish vectors
    vectors = np.eye(8, dtype=np.float32)[:3]
    # Make query closer to record 0
    vectors[0] = np.array([1, 0.1, 0, 0, 0, 0, 0, 0], dtype=np.float32)

    store = KnowledgeStore(settings)
    store.build(records, vectors)
    store.save({"source_type": "test"})

    loaded = KnowledgeStore(settings)
    loaded.load()
    hits = loaded.search(vectors[0], top_k=2)
    assert hits[0].record.id == 0
    assert hits[0].score > hits[1].score
