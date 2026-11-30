from disconnected_ai.html_text import html_to_text


def test_strips_scripts_and_prefers_content_div():
    html = """
    <html><body>
      <script>evil()</script>
      <div id="mw-content-text"><p>Climate change is real.</p><p>Second para.</p></div>
      <nav>ignore me</nav>
    </body></html>
    """
    text = html_to_text(html)
    assert "Climate change is real." in text
    assert "Second para." in text
    assert "evil" not in text
    assert "ignore me" not in text
