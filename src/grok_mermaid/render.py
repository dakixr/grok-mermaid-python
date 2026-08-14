"""Public Mermaid rendering and source-fallback functions."""

from __future__ import annotations

import textwrap

from .layout import layout
from .model import MermaidArt, Span
from .parser import parse_flowchart
from .width import cell_width


def diagram_kind(source: str) -> str | None:
    """Return the declared Mermaid kind without attempting to render it."""

    first = next(
        (line.strip().lower() for line in source.splitlines() if line.strip()), ""
    )
    if first.startswith(("graph", "flowchart")):
        return "flowchart"
    if first.startswith(("statediagram", "stateDiagram".lower())):
        return "state"
    if first.startswith("classdiagram"):
        return "class"
    if first.startswith("erdiagram"):
        return "er"
    if first.startswith("sequencediagram"):
        return "sequence"
    return None


def render(source: str) -> MermaidArt | None:
    """Render Mermaid source as terminal art, or return ``None`` when unsupported."""

    if diagram_kind(source) != "flowchart":
        return None
    graph = parse_flowchart(source)
    return layout(graph) if graph is not None else None


def source_box(source: str, max_width: int | None = None) -> MermaidArt:
    """Frame Mermaid source for a graceful width or syntax fallback."""

    lines = source.strip("\n").splitlines() or [""]
    available = None if max_width is None else max(1, max_width - 4)
    wrapped = [part for line in lines for part in _wrap(line, available)]
    content_width = max((cell_width(line) for line in wrapped), default=0)
    border = "─" * (content_width + 2)
    plain = [
        f"┌{border}┐",
        *[f"│ {line}{' ' * (content_width - cell_width(line))} │" for line in wrapped],
        f"└{border}┘",
    ]
    return MermaidArt(
        plain, [[Span(line, "none")] for line in plain], content_width + 4, []
    )


def _wrap(line: str, width: int | None) -> list[str]:
    if width is None or cell_width(line) <= width:
        return [line]
    return textwrap.wrap(
        line, width=width, replace_whitespace=False, drop_whitespace=False
    ) or [""]
