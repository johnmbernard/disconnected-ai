from pathlib import Path

import pytest

from disconnected_ai.zim import iter_articles

CLIMATE_ZIM = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "zim"
    / "wikipedia_en_climate-change_mini.zim"
)


@pytest.mark.skipif(not CLIMATE_ZIM.is_file(), reason="climate-change mini ZIM not downloaded")
def test_extracts_named_climate_articles():
    titles = {article.title for article in iter_articles(CLIMATE_ZIM, limit=25)}
    assert "100-year flood" in titles
    article = next(a for a in iter_articles(CLIMATE_ZIM, limit=25) if a.title == "100-year flood")
    assert "1%" in article.text or "hundred years" in article.text.lower()
