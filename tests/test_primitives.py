"""Exact low-level contracts inherited from grok-mermaid v0.2.2."""

from grok_mermaid.canvas import Canvas, draw_text
from grok_mermaid.labels import (
    LABEL_BREAK_CHARS,
    MAX_LINES,
    WRAP_WIDTH,
    decode_html_entities,
    wrap_label,
)
from grok_mermaid.width import cell_width, cluster_width


def test_width_contract_for_ascii_cjk_and_zero_width_characters() -> None:
    assert cell_width("abc") == 3
    assert all(cluster_width(char) == 1 for char in "─┼╭…▼◄●«")
    assert cell_width("日本語ab") == 8
    assert cluster_width("한") == cluster_width("Ａ") == 2
    assert cell_width("e\u0301") == 1
    assert cell_width("\u00ad") == cell_width("\u200b") == 0
    assert cell_width("\u0301") == 0
    assert cell_width("a\u00adb") == 2
    assert cell_width("a\tb") == 3


def test_width_contract_for_emoji_and_grapheme_sequences() -> None:
    expected = {
        "🙂": 2,
        "👨": 2,
        "👨‍👩": 2,
        "👨‍👩‍👧": 2,
        "👨‍👩‍👧‍👦": 2,
        "👩‍💻": 2,
        "👍🏽": 2,
        "❤": 1,
        "❤️": 2,
        "⚠️": 2,
        "1️⃣": 2,
        "🇬🇧": 2,
        "가": 2,
    }
    assert {value: cluster_width(value) for value in expected} == expected
    assert cell_width("👨‍👩‍👧👨‍👩‍👧") == 4
    assert cell_width("🇬🇧🇬") == 3


def test_entity_decoder_matches_named_numeric_and_security_rules() -> None:
    assert decode_html_entities("&lt;a&gt; &amp; &quot;x&quot; &apos;y&apos;") == (
        "<a> & \"x\" 'y'"
    )
    assert decode_html_entities("it's &#60;ok&#62;") == "it's <ok>"
    assert decode_html_entities("&#x3c;tag&#X3E; &#x27;q&#x27;") == "<tag> 'q'"
    assert decode_html_entities("&amp;lt;") == "&lt;"
    assert decode_html_entities("a &foo; b & c") == "a &foo; b & c"
    assert decode_html_entities("a&#27;b&#0;c") == "a&#27;b&#0;c"
    assert decode_html_entities("x&#x1b;y") == "x&#x1b;y"


def test_label_wrapping_preserves_boundaries_and_truncates_at_the_cap() -> None:
    boundary = wrap_label("mark_filter_restore_context", WRAP_WIDTH, MAX_LINES)
    assert boundary[0].endswith("_")
    assert "".join(boundary) == "mark_filter_restore_context"
    assert all(
        any(line.endswith(char) for char in LABEL_BREAK_CHARS) for line in boundary[:-1]
    )
    token = "a" * 40
    assert "".join(wrap_label(token, WRAP_WIDTH, MAX_LINES)) == token
    long_id = "_".join(["segment"] * 20)
    truncated = wrap_label(long_id, WRAP_WIDTH, MAX_LINES)
    assert len(truncated) == MAX_LINES
    assert truncated[-1].endswith("…")


def test_canvas_preserves_non_ascii_whitespace_and_span_contract() -> None:
    canvas = Canvas(6, 1)
    draw_text(canvas, "ab ", 0, 0, "text")
    art = canvas.to_art()
    assert art.plain == ["ab "]
    assert "".join(span.text for span in art.styled[0]) == art.plain[0]
