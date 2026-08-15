"""Ranked block layout used by class and entity-relationship diagrams."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .art import art_from_lines, hstack
from .width import cell_width


@dataclass(frozen=True, slots=True)
class Relation:
    source: str
    target: str
    label: str = ""
    dotted: bool = False
    head: str = "▼"


def ranked_blocks(
    blocks: dict[str, list[str]],
    relations: list[Relation],
    *,
    direction: str = "down",
    warnings: list[str] | None = None,
):
    """Render semantic blocks in graph ranks with labelled connectors."""

    ranks = _ranks(blocks, relations)
    grouped: dict[int, list[str]] = defaultdict(list)
    for identifier in blocks:
        grouped[ranks[identifier]].append(identifier)
    ordered = [grouped[rank] for rank in sorted(grouped)]
    if direction in {"up", "left"}:
        ordered.reverse()
    if direction in {"right", "left"}:
        lines = _horizontal(blocks, ordered, relations, direction)
    else:
        lines = _vertical(blocks, ordered, relations, direction)
    return art_from_lines(lines, warnings)


def _ranks(blocks: dict[str, list[str]], relations: list[Relation]) -> dict[str, int]:
    incoming: dict[str, list[str]] = defaultdict(list)
    for relation in relations:
        if relation.source != relation.target:
            incoming[relation.target].append(relation.source)
    result: dict[str, int] = {}

    def visit(identifier: str, stack: set[str]) -> int:
        if identifier in result:
            return result[identifier]
        if identifier in stack:
            return 0
        stack.add(identifier)
        value = max(
            (visit(parent, stack) + 1 for parent in incoming[identifier]), default=0
        )
        stack.remove(identifier)
        result[identifier] = value
        return value

    for identifier in blocks:
        visit(identifier, set())
    return result


def _vertical(
    blocks: dict[str, list[str]],
    ordered: list[list[str]],
    relations: list[Relation],
    direction: str,
) -> list[str]:
    rows = [
        hstack([blocks[identifier] for identifier in rank], gap=3) for rank in ordered
    ]
    width = max(
        (max((cell_width(line) for line in row), default=0) for row in rows), default=0
    )
    output: list[str] = []
    for index, row in enumerate(rows):
        output.extend(_center(line, width) for line in row)
        if index == len(rows) - 1:
            continue
        crossing = _crossing_relations(ordered[index], ordered[index + 1], relations)
        dotted = bool(crossing) and all(relation.dotted for relation in crossing)
        label = " · ".join(relation.label for relation in crossing if relation.label)
        arrow = (
            crossing[0].head
            if len(crossing) == 1
            else "▲"
            if direction == "up"
            else "▼"
        )
        output.append(_center("╎" if dotted else "│", width))
        if label:
            output.append(_center(label, width))
        output.append(_center(arrow, width))
    return output


def _horizontal(
    blocks: dict[str, list[str]],
    ordered: list[list[str]],
    relations: list[Relation],
    direction: str,
) -> list[str]:
    columns = [
        hstack([blocks[identifier] for identifier in rank], gap=2) for rank in ordered
    ]
    connectors: list[list[str]] = []
    for index in range(len(columns) - 1):
        crossing = _crossing_relations(ordered[index], ordered[index + 1], relations)
        label = " · ".join(relation.label for relation in crossing if relation.label)
        arrow = "◀" if direction == "left" else "▶"
        connectors.append(
            [
                label,
                ("╌" if crossing and all(r.dotted for r in crossing) else "─") * 3
                + arrow,
            ]
        )
    height = max((len(column) for column in columns), default=0)
    output: list[str] = []
    for row in range(height):
        pieces: list[str] = []
        for index, column in enumerate(columns):
            col_width = max((cell_width(line) for line in column), default=0)
            line = column[row] if row < len(column) else ""
            pieces.append(line + " " * (col_width - cell_width(line)))
            if index < len(connectors):
                connector = connectors[index]
                pieces.append(
                    connector[1]
                    if row == height // 2
                    else connector[0]
                    if row == height // 2 - 1
                    else " " * max(4, cell_width(connector[0]))
                )
        output.append(" ".join(pieces).rstrip())
    return output


def _crossing_relations(
    first: list[str], second: list[str], relations: list[Relation]
) -> list[Relation]:
    first_set, second_set = set(first), set(second)
    return [
        relation
        for relation in relations
        if (relation.source in first_set and relation.target in second_set)
        or (relation.target in first_set and relation.source in second_set)
    ]


def _center(text: str, width: int) -> str:
    padding = max(0, width - cell_width(text))
    return " " * (padding // 2) + text
