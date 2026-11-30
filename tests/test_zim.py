from pathlib import Path

import pytest

from disconnected_ai.zim import archive_summary, iter_articles

ZIM = Path(__file__).resolve().parents[1] / "data" / "zim" / "small.zim"


@pytest.mark.skipif(not ZIM.is_file(), reason="small.zim fixture missing")
def test_archive_summary_and_iter():
    summary = archive_summary(ZIM)
    assert summary["all_entry_count"] > 0

    articles = list(iter_articles(ZIM, limit=5, min_chars=1))
    # small.zim may have little HTML; just ensure the iterator is stable
    assert isinstance(articles, list)
