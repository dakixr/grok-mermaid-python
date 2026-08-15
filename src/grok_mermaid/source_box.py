"""Faithful source fallback box from grok-mermaid v0.2.2."""

from __future__ import annotations

from .labels import src_lines, strip_controls
from .model import MermaidArt, Span
from .width import cell_width, measured


def source_box(source: str, max_width: int | None = None) -> MermaidArt:
    source = strip_controls(source)
    words = source.split()
    header = words[0] if words else "diagram"
    title = f" mermaid: {header} "
    limit = None if max_width is None else max(8, max(0, max_width - 4))
    body: list[str] = []
    started = False
    for raw_line in src_lines(source):
        line = raw_line.rstrip()
        if not started and not line:
            continue
        started = True
        body.extend(_chunk_line(line, limit))
    content_width = max([cell_width(title), *(cell_width(line) for line in body), 0])
    inner = content_width + 2
    rule = "─" * max(0, inner - cell_width(title))
    plain = [f"╭{title}{rule}╮"]
    styled = [[Span("╭", "border"), Span(title, "title"), Span(f"{rule}╮", "border")]]
    for line in body:
        padding = " " * max(0, content_width - cell_width(line))
        plain.append(f"│ {line}{padding} │")
        styled.append(
            [
                Span("│ ", "border"),
                Span(line, "text"),
                Span(f"{padding} │", "border"),
            ]
        )
    bottom = f"╰{'─' * inner}╯"
    plain.append(bottom)
    styled.append([Span(bottom, "border")])
    return MermaidArt(plain, styled, inner + 2, [])


def _chunk_line(line: str, limit: int | None) -> list[str]:
    if limit is None or cell_width(line) <= limit:
        return [line]
    output: list[str] = []
    current = ""
    current_width = 0
    for cluster, width in measured(line):
        if current_width + width > limit and current:
            output.append(current)
            current, current_width = "", 0
        current += cluster
        current_width += width
    if current:
        output.append(current)
    return output
