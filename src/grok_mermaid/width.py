"""Terminal-cell measurement matching grok-mermaid's grapheme semantics."""

from __future__ import annotations

import regex
from wcwidth import wcwidth

_VS16 = "\ufe0f"


def _is_regional(character: str) -> bool:
    return 0x1F1E6 <= ord(character) <= 0x1F1FF


def graphemes(text: str) -> list[str]:
    """Split text into Unicode extended grapheme clusters."""

    return regex.findall(r"\X", text)


def cluster_width(cluster: str) -> int:
    """Return the painted width of one grapheme cluster."""

    width = 0
    regional = 0
    for character in cluster:
        if _is_regional(character):
            regional += 1
            character_width = 1
        elif character == "\u00ad":
            character_width = 0
        else:
            measured_width = wcwidth(character)
            character_width = measured_width if measured_width >= 0 else 1
        width = max(width, character_width)
    return 2 if _VS16 in cluster or regional >= 2 else width


def measured(text: str) -> list[tuple[str, int]]:
    """Return every grapheme cluster paired with its terminal width."""

    return [(cluster, cluster_width(cluster)) for cluster in graphemes(text)]


def cell_width(text: str) -> int:
    """Return terminal-cell width using the same units used for painting."""

    return sum(width for _, width in measured(text))


string_width = cell_width


def pad_cells(text: str, width: int) -> str:
    """Pad text on the right to exactly *width* terminal cells."""

    return text + " " * max(0, width - cell_width(text))


def truncate_cells(text: str, width: int) -> str:
    """Truncate text without splitting a grapheme cluster."""

    result: list[str] = []
    used = 0
    for cluster, cluster_width_value in measured(text):
        if used + cluster_width_value > width:
            break
        result.append(cluster)
        used += cluster_width_value
    return "".join(result)
