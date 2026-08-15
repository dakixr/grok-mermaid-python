"""Shared helpers for constructing width-safe terminal art."""

from __future__ import annotations

import html
import re

from .model import MermaidArt, Span
from .width import cell_width

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_HTML_TAG = re.compile(r"<[^>]*>")
_BORDER = frozenset("┌┐└┘╭╮╰╯├┤┬┴┼─│═║╱╲△◇◆")
_EDGE = frozenset("▶◀▲▼×●╌┄┆╎▏")


def clean_text(text: str) -> str:
    """Normalize Mermaid label text for safe terminal display."""

    text = (
        _CONTROL.sub("", text)
        .replace("\t", "    ")
        .replace("<br/>", "\n")
        .replace("<br>", "\n")
    )
    text = _HTML_TAG.sub("", text)
    text = html.unescape(text).replace("`", "")
    text = re.sub(r"\*\*|__|(?<!\w)[*_](?!\w)", "", text)
    return text.strip().strip('"')


def art_from_lines(lines: list[str], warnings: list[str] | None = None) -> MermaidArt:
    """Build a public art value while enforcing its width/span invariants."""

    normalized = [line.rstrip() for line in lines]
    while normalized and not normalized[0]:
        normalized.pop(0)
    while normalized and not normalized[-1]:
        normalized.pop()
    return MermaidArt(
        plain=normalized,
        styled=[_semantic_spans(line) for line in normalized],
        width=max((cell_width(line) for line in normalized), default=0),
        warnings=list(warnings or []),
    )


def _semantic_spans(line: str) -> list[Span]:
    spans: list[Span] = []
    current_class = None
    current: list[str] = []
    for character in line:
        cls = (
            "none"
            if character.isspace()
            else "border"
            if character in _BORDER
            else "edge"
            if character in _EDGE
            else "text"
        )
        if cls != current_class and current:
            spans.append(Span("".join(current), current_class))  # type: ignore[arg-type]
            current = []
        current_class = cls
        current.append(character)
    if current:
        spans.append(Span("".join(current), current_class))  # type: ignore[arg-type]
    return spans


def box_lines(
    title: str,
    sections: list[list[str]] | None = None,
    *,
    rounded: bool = False,
) -> list[str]:
    """Draw a box with an optional sequence of ruled compartments."""

    title = clean_text(title) or "?"
    sections = [[clean_text(line) for line in section] for section in sections or []]
    content = [title, *(line for section in sections for line in section)]
    width = max(3, max((cell_width(line) for line in content), default=0) + 2)
    tl, tr, bl, br = ("╭", "╮", "╰", "╯") if rounded else ("┌", "┐", "└", "┘")
    lines = [tl + "─" * width + tr, "│" + _center(title, width) + "│"]
    for section in sections:
        if not section:
            continue
        lines.append("├" + "─" * width + "┤")
        lines.extend("│" + _left(line, width) + "│" for line in section)
    lines.append(bl + "─" * width + br)
    return lines


def hstack(blocks: list[list[str]], gap: int = 3) -> list[str]:
    """Place rectangular line blocks side by side, aligned at the top."""

    if not blocks:
        return []
    widths = [max((cell_width(line) for line in block), default=0) for block in blocks]
    height = max(len(block) for block in blocks)
    result: list[str] = []
    for row in range(height):
        pieces = []
        for index, block in enumerate(blocks):
            line = block[row] if row < len(block) else ""
            pieces.append(line + " " * (widths[index] - cell_width(line)))
        result.append((" " * gap).join(pieces).rstrip())
    return result


def _left(text: str, width: int) -> str:
    return " " + text + " " * max(0, width - cell_width(text) - 1)


def _center(text: str, width: int) -> str:
    padding = max(0, width - cell_width(text))
    return " " * (padding // 2) + text + " " * (padding - padding // 2)
