from disconnected_ai.query import strip_thinking


def test_strip_full_think_block():
    raw = "<think>secret reasoning</think>\n\nFinal answer."
    assert strip_thinking(raw) == "Final answer."


def test_strip_close_only_marker():
    raw = "I should reason carefully.\n</think>\n\nBattery lasts 18 hours."
    assert strip_thinking(raw) == "Battery lasts 18 hours."
