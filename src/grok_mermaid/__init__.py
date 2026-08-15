"""Render Mermaid flowcharts as Unicode terminal art."""

from .ansi import DEFAULT_THEME, to_ansi, toAnsi
from .model import MermaidArt, Span
from .render import diagram_kind, render, source_box

diagramKind = diagram_kind
sourceBox = source_box

__all__ = [
    "DEFAULT_THEME",
    "MermaidArt",
    "Span",
    "diagramKind",
    "diagram_kind",
    "render",
    "sourceBox",
    "source_box",
    "toAnsi",
    "to_ansi",
]
