from pathlib import Path

from fastapi.testclient import TestClient

from disconnected_ai.app import create_app
from disconnected_ai.config import Settings
from disconnected_ai.demo import answer_demo
from disconnected_ai.kb_status import (
    format_kb_summary,
    is_kb_meta_question,
    live_snapshot,
    sample_snapshot,
)


ROOT = Path(__file__).resolve().parents[1]


def test_detects_kb_meta_questions():
    assert is_kb_meta_question("What is your knowledge base currently?")
    assert is_kb_meta_question("What is the current knowledge base?")
    assert is_kb_meta_question("Describe the current knowledge base")
    assert is_kb_meta_question("knowledge base status")
    assert is_kb_meta_question("How many chunks do you have?")
    assert is_kb_meta_question("Are you in sample mode?")
    assert is_kb_meta_question("current knowledge base")
    assert is_kb_meta_question("What's the loaded KB?")


def test_ignores_content_questions():
    assert not is_kb_meta_question("What is Kiwix?")
    assert not is_kb_meta_question("What is a 100-year flood?")
    assert not is_kb_meta_question("What is the greenhouse effect?")
    assert not is_kb_meta_question("What is albedo?")


def test_sample_summary_is_honest():
    summary = format_kb_summary(sample_snapshot())
    assert "sample mode" in summary.lower()
    assert "7" in summary
    assert "sample/kiwix.txt" in summary
    assert "sample/climate.txt" in summary
    assert "raven" not in summary.lower()
    assert "kiwix" in summary.lower()


def test_answer_demo_meta_bypasses_rag():
    for question in (
        "What is your knowledge base currently?",
        "What is the current knowledge base?",
    ):
        result = answer_demo(question)
        assert result.mode == "sample"
        assert "sample mode" in result.answer.lower()
        assert "chunk count" in result.answer.lower()
        assert "raven" not in result.answer.lower()
        assert result.hits == []


def test_answer_demo_content_uses_climate_corpus():
    result = answer_demo("What is a 100-year flood?")
    assert "1%" in result.answer or "100-year flood" in result.answer.lower()
    assert "raven" not in result.answer.lower()


def test_chat_api_answers_kb_status_in_sample_mode():
    client = TestClient(create_app(Settings(knowledge_dir=ROOT / "knowledge" / "missing")))
    response = client.post(
        "/api/chat",
        json={"question": "What is the current knowledge base?"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "sample"
    assert "sample mode" in payload["answer"].lower()
    assert "chunk count" in payload["answer"].lower()
    assert "raven" not in payload["answer"].lower()
    assert payload["sources"] == []


def test_live_snapshot_without_kb(tmp_path: Path):
    settings = Settings(knowledge_dir=tmp_path / "empty-kb")
    snap = live_snapshot(settings)
    assert snap.mode == "live"
    assert snap.ready is False
    assert "no" in format_kb_summary(snap).lower()
