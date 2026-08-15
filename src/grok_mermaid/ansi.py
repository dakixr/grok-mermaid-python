"""ANSI colour mapping for semantic Mermaid art spans."""

from __future__ import annotations

from collections.abc import Mapping

from .model import MermaidArt

DEFAULT_THEME = {
    "border": "2",
    "text": "37",
    "edge": "36",
    "edgeLabel": "90",
    "title": "1;36",
}


def to_ansi(art: MermaidArt, theme: Mapping[str, str] | None = None) -> list[str]:
    """Paint semantic spans with SGR parameters and return terminal rows."""

    active = {**DEFAULT_THEME, **(theme or {})}
    rows: list[str] = []
    for spans in art.styled:
        pieces: list[str] = []
        for span in spans:
            sgr = active.get(span.cls)
            pieces.append(f"\x1b[{sgr}m{span.text}\x1b[0m" if sgr else span.text)
        rows.append("".join(pieces))
    return rows


toAnsi = to_ansi
