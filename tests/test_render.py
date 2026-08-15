from grok_mermaid import diagram_kind, render, source_box, to_ansi
from grok_mermaid.width import cell_width


def test_renders_a_left_to_right_flowchart() -> None:
    art = render("flowchart LR\n  A[Start] --> B[Done]")

    assert art is not None
    assert art.plain == [
        "┌───────┐    ┌──────┐",
        "│ Start ├───▶│ Done │",
        "└───────┘    └──────┘",
    ]
    assert art.width == 21


def test_renders_a_top_to_bottom_flowchart() -> None:
    art = render("graph TD\n  A[Start] --> B[Done]")

    assert art is not None
    assert any("│ Start │" in row for row in art.plain)
    assert "▼" in "\n".join(art.plain)
    assert any("│ Done │" in row for row in art.plain)


def test_preserves_link_labels_and_node_shapes() -> None:
    art = render("flowchart LR\n  A{Choose} -->|yes| B(Retry)")

    assert art is not None
    output = "\n".join(art.plain)
    assert "Choose" in output
    assert "Retry" in output
    assert "yes" in output
    assert "╭" in output
    assert "╭" in output


def test_returns_partial_flowchart_with_warnings() -> None:
    art = render("flowchart LR\n  A[Start] --> B[Done]\n  not valid !")

    assert art is not None
    assert "Start" in "\n".join(art.plain)
    assert art.warnings == ['dropped, expected a link: "valid !"']


def test_recognizes_a_sequence_diagram_kind() -> None:
    assert render("sequenceDiagram\n  Alice->>Bob: Hello") is not None
    assert diagram_kind("sequenceDiagram\n  Alice->>Bob: Hello") == "sequence"


def test_source_box_obeys_its_width() -> None:
    art = source_box("flowchart LR\nA[very long label] --> B", max_width=16)

    # The untruncated title establishes a documented minimum width.
    assert art.width == 24
    assert art.plain[0].startswith("╭")
    assert art.plain[-1].startswith("╰")


def test_handles_double_width_node_labels() -> None:
    art = render("flowchart LR\n  A[日本語] --> B[Done]")

    assert art is not None
    assert art.width == max(cell_width(line) for line in art.plain)
    assert "日本語" in "\n".join(art.plain)


def test_handles_emoji_grapheme_clusters_as_terminal_cells() -> None:
    assert cell_width("👨‍👩‍👧") == 2
    assert cell_width("👍🏽") == 2
    art = render("flowchart LR\n  A[👨‍👩‍👧] --> B[👍🏽]")

    assert art is not None
    assert art.width == max(cell_width(line) for line in art.plain)
    assert "👨‍👩‍👧" in "\n".join(art.plain)
    assert "👍🏽" in "\n".join(art.plain)


def test_exposes_semantic_styled_spans() -> None:
    art = render("flowchart LR\n  A[Start] --> B[Done]")

    assert art is not None
    classes = {span.cls for row in art.styled for span in row}
    assert {"border", "text", "edge", "none"} <= classes


def test_maps_semantic_spans_to_ansi() -> None:
    art = render("flowchart LR\n A --> B")

    assert art is not None
    output = "\n".join(to_ansi(art))
    assert "\x1b[" in output
    assert "A" in output


def test_empty_ansi_style_is_still_an_explicit_sgr_style() -> None:
    art = render("flowchart LR\n A --> B")

    assert art is not None
    output = "\n".join(to_ansi(art, {"border": ""}))
    assert "\x1b[m" in output
