"""Terminal-cell width helpers with no optional dependencies."""

from __future__ import annotations

import unicodedata


def cell_width(text: str) -> int:
    """Return the terminal-cell width of *text*.

    Combining marks take no cells; East Asian wide and full-width characters
    take two. This matches common terminal behaviour closely enough for layout.
    """

    width = 0
    for character in text:
        if unicodedata.combining(character):
            continue
        width += 2 if unicodedata.east_asian_width(character) in {"F", "W"} else 1
    return width


def pad_cells(text: str, width: int) -> str:
    """Pad text on the right to exactly *width* terminal cells."""

    return text + " " * max(0, width - cell_width(text))


def truncate_cells(text: str, width: int) -> str:
    """Truncate text without splitting a double-width terminal cell."""

    result: list[str] = []
    used = 0
    for character in text:
        character_width = cell_width(character)
        if used + character_width > width:
            break
        result.append(character)
        used += character_width
    return "".join(result)
