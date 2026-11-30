from disconnected_ai.chunking import chunk_text


def test_chunk_respects_paragraphs_and_word_budget():
    text = "alpha beta gamma\n\n" + ("word " * 50).strip() + "\n\n" + ("more " * 40).strip()
    chunks = chunk_text(text, max_words=60)
    assert len(chunks) >= 2
    assert all(len(chunk.split()) <= 60 or chunk.count("\n\n") == 0 for chunk in chunks)


def test_empty_and_whitespace():
    assert chunk_text("   \n\n  ") == []


def test_oversized_paragraph_becomes_single_chunk():
    paragraph = " ".join(f"w{i}" for i in range(300))
    chunks = chunk_text(paragraph, max_words=50)
    assert len(chunks) == 1
    assert chunks[0] == paragraph
