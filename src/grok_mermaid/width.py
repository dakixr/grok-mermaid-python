"""Terminal-cell width helpers with no optional dependencies."""

from __future__ import annotations

import unicodedata

from wcwidth import wcswidth


def cell_width(text: str) -> int:
    """Return the terminal-cell width of *text*.

    Combining marks take no cells; East Asian wide and full-width characters
    take two. This matches common terminal behaviour closely enough for layout.
    """

    width = wcswidth(text)
    if width >= 0:
        return width
    return sum(max(0, wcswidth(character)) for character in text)


def pad_cells(text: str, width: int) -> str:
    """Pad text on the right to exactly *width* terminal cells."""

    return text + " " * max(0, width - cell_width(text))


def graphemes(text: str) -> list[str]:
    """Split text into the grapheme clusters terminals commonly treat as cells."""

    result: list[str] = []
    current = ""
    for character in text:
        joins = bool(current) and (
            character == "\u200d"
            or current.endswith("\u200d")
            or bool(unicodedata.combining(character))
            or character in {"\ufe0e", "\ufe0f", "\u20e3"}
            or "\U0001f3fb" <= character <= "\U0001f3ff"
        )
        if joins:
            current += character
        else:
            if current:
                result.append(current)
            current = character
    if current:
        result.append(current)
    return result


def truncate_cells(text: str, width: int) -> str:
    """Truncate text without splitting a double-width terminal cell."""

    result: list[str] = []
    used = 0
    for character in graphemes(text):
        character_width = cell_width(character)
        if used + character_width > width:
            break
        result.append(character)
        used += character_width
    return "".join(result)
