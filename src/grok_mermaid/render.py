"""Public Mermaid rendering and source-fallback functions."""

from __future__ import annotations

from .art import art_from_lines
from .compat import compat_kind, compat_render
from .layout import layout
from .model import MermaidArt
from .parser import parse_flowchart
from .width import cell_width

_KINDS = {
    "graph": "flowchart",
    "flowchart": "flowchart",
    "statediagram": "state",
    "statediagram-v2": "state",
    "classdiagram": "class",
    "erdiagram": "er",
    "sequencediagram": "sequence",
    "pie": "pie",
    "mindmap": "mindmap",
    "timeline": "timeline",
    "gitgraph": "gitgraph",
}


def diagram_kind(source: str) -> str | None:
    """Return the declared Mermaid kind without attempting to render it."""

    original = compat_kind(source)
    if original is not None:
        return original
    first = next((line.strip() for line in source.splitlines() if line.strip()), "")
    if first == "---":
        lines = source.splitlines()
        try:
            closing = lines.index("---", 1)
        except ValueError:
            return None
        first = next(
            (line.strip() for line in lines[closing + 1 :] if line.strip()), ""
        )
    header = first.split(maxsplit=1)[0].lower() if first else ""
    return _KINDS.get(header)


def render(source: str) -> MermaidArt | None:
    """Render Mermaid source as terminal art, or return ``None`` when unsupported."""

    source, title = _frontmatter(source)
    kind = diagram_kind(source)
    art: MermaidArt | None
    if kind in {"flowchart", "state", "class", "er", "sequence"}:
        # Preserve the complete v0.2.2 grammar, layout, warnings, and streaming
        # salvage behavior byte-for-byte through the compatibility engine.
        art = compat_render(source)
        if art is None and kind == "flowchart":
            graph = parse_flowchart(source)
            art = layout(graph) if graph is not None else None
        elif art is None and kind == "state":
            from .state import render_state

            art = render_state(source)
        elif art is None and kind == "class":
            from .class_diagram import render_class

            art = render_class(source)
        elif art is None and kind == "er":
            from .er_diagram import render_er

            art = render_er(source)
        elif art is None and kind == "sequence":
            from .sequence import render_sequence

            art = render_sequence(source)
    elif kind == "pie":
        from .extras import render_pie

        art = render_pie(source)
    elif kind == "mindmap":
        from .extras import render_mindmap

        art = render_mindmap(source)
    elif kind == "timeline":
        from .extras import render_timeline

        art = render_timeline(source)
    elif kind == "gitgraph":
        from .extras import render_gitgraph

        art = render_gitgraph(source)
    else:
        art = None
    if art is not None and title:
        width = max(art.width, cell_width(title))
        padding = " " * max(0, (width - cell_width(title)) // 2)
        art = art_from_lines([padding + title, "", *art.plain], art.warnings)
    return art


def _frontmatter(source: str) -> tuple[str, str]:
    lines = source.splitlines()
    if not lines or lines[0].strip() != "---":
        return source, ""
    try:
        closing = next(
            index for index in range(1, len(lines)) if lines[index].strip() == "---"
        )
    except StopIteration:
        return source, ""
    title = ""
    for line in lines[1:closing]:
        if line.strip().lower().startswith("title:"):
            title = line.split(":", 1)[1].strip().strip('"')
    return "\n".join(lines[closing + 1 :]), title
