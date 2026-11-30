"""HTML → plain text extraction for ZIM articles."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup


_NOISE_TAGS = (
    "script",
    "style",
    "noscript",
    "nav",
    "footer",
    "header",
    "aside",
    "form",
    "svg",
)


def html_to_text(html: str) -> str:
    """Strip markup and collapse whitespace into readable plain text."""
    soup = BeautifulSoup(html, "lxml")

    for tag in soup(_NOISE_TAGS):
        tag.decompose()

    # Prefer the main content region when Wikipedia-style markup is present.
    root = (
        soup.find("div", id="mw-content-text")
        or soup.find("main")
        or soup.find("article")
        or soup.body
        or soup
    )

    text = root.get_text("\n", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()
