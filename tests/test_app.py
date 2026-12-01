from pathlib import Path

from fastapi.testclient import TestClient

from disconnected_ai.app import create_app
from disconnected_ai.config import Settings


ROOT = Path(__file__).resolve().parents[1]
KIWIX = ROOT / "knowledge" / "kiwix"


def test_index_and_health():
    settings = Settings(knowledge_dir=KIWIX if KIWIX.exists() else ROOT / "knowledge")
    client = TestClient(create_app(settings))

    index = client.get("/")
    assert index.status_code == 200
    assert "Disconnected AI" in index.text

    css = client.get("/static/app.css")
    assert css.status_code == 200

    health = client.get("/api/health")
    assert health.status_code == 200
    payload = health.json()
    assert "ollama" in payload
    assert "knowledge" in payload


def test_chat_requires_question():
    client = TestClient(create_app(Settings(knowledge_dir=ROOT / "knowledge" / "missing")))
    response = client.post("/api/chat", json={"question": "   "})
    assert response.status_code == 422
