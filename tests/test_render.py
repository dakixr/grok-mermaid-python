from grok_mermaid import diagram_kind, render, source_box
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
    assert "│ Start │" in art.plain
    assert "▼" in "\n".join(art.plain)
    assert "│ Done │" in art.plain


def test_preserves_link_labels_and_node_shapes() -> None:
    art = render("flowchart LR\n  A{Choose} -->|yes| B(Retry)")

    assert art is not None
    output = "\n".join(art.plain)
    assert "Choose" in output
    assert "Retry" in output
    assert "yes" in output
    assert "╱" in output
    assert "╭" in output


def test_returns_partial_flowchart_with_warnings() -> None:
    art = render("flowchart LR\n  A[Start] --> B[Done]\n  not valid !")

    assert art is not None
    assert "Start" in "\n".join(art.plain)
    assert art.warnings == ['dropped, unreadable statement: "not valid !"']


def test_rejects_an_unsupported_diagram_kind() -> None:
    assert render("sequenceDiagram\n  Alice->>Bob: Hello") is None
    assert diagram_kind("sequenceDiagram\n  Alice->>Bob: Hello") == "sequence"


def test_source_box_obeys_its_width() -> None:
    art = source_box("flowchart LR\nA[very long label] --> B", max_width=16)

    assert art.width <= 16
    assert art.plain[0].startswith("┌")
    assert art.plain[-1].startswith("└")


def test_handles_double_width_node_labels() -> None:
    art = render("flowchart LR\n  A[日本語] --> B[Done]")

    assert art is not None
    assert art.width == max(cell_width(line) for line in art.plain)
    assert "日本語" in "\n".join(art.plain)
