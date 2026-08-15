"""State-diagram parsing built on the shared directed-graph layout."""

from __future__ import annotations

import re

from .art import clean_text
from .layout import layout
from .model import Direction, Edge, Graph, Node

_HEADER = re.compile(r"^stateDiagram(?:-v2)?\s*$", re.IGNORECASE)
_ALIAS = re.compile(r'^state\s+"(?P<label>.+?)"\s+as\s+(?P<id>[\w.-]+)$', re.I)
_CHOICE = re.compile(r"^state\s+(?P<id>[\w.-]+)\s+<<choice>>$", re.I)
_DESCRIPTION = re.compile(r"^(?P<id>[\w.-]+)\s*:\s*(?P<label>.+)$")


def render_state(source: str):
    lines = [line.strip() for line in source.splitlines()]
    if not lines or not _HEADER.match(lines[0]):
        return None
    graph = Graph("down", {}, [], {}, [])
    terminal_index = 0
    skip_note = False
    for line in lines[1:]:
        if not line or line.startswith("%%"):
            continue
        lowered = line.lower()
        if skip_note:
            skip_note = lowered != "end note"
            continue
        if lowered.startswith("note "):
            skip_note = ":" not in line
            continue
        if lowered.startswith("direction "):
            graph.direction = _direction(line.split(maxsplit=1)[1])
            continue
        if line in {"{", "}", "end"} or line.endswith("{"):
            continue
        alias = _ALIAS.match(line)
        if alias:
            _node(graph, alias.group("id"), clean_text(alias.group("label")))
            continue
        choice = _CHOICE.match(line)
        if choice:
            _node(graph, choice.group("id"), choice.group("id"), "diamond")
            continue
        if "-->" in line:
            segments = [part.strip() for part in line.split("-->")]
            previous = _state_id(segments[0], graph, terminal_index)
            if segments[0] == "[*]":
                terminal_index += 1
            for segment in segments[1:]:
                raw_target, separator, label = segment.partition(":")
                target = _state_id(raw_target.strip(), graph, terminal_index)
                if raw_target.strip() == "[*]":
                    terminal_index += 1
                if previous and target:
                    graph.edges.append(
                        Edge(previous, target, clean_text(label) if separator else None)
                    )
                previous = target
            continue
        description = _DESCRIPTION.match(line)
        if description:
            _node(
                graph, description.group("id"), clean_text(description.group("label"))
            )
            continue
        if re.fullmatch(r"[\w.-]+", line):
            _node(graph, line, line)
        else:
            graph.warnings.append(f'dropped, unreadable statement: "{line}"')
    return layout(graph) if graph.nodes else None


def _state_id(raw: str, graph: Graph, terminal_index: int) -> str | None:
    raw = raw.strip()
    if raw == "[*]":
        identifier = f"__terminal_{terminal_index}"
        _node(graph, identifier, "●", "round")
        return identifier
    if not re.fullmatch(r"[\w.-]+", raw):
        return None
    _node(graph, raw, raw, "round")
    return raw


def _node(graph: Graph, identifier: str, label: str, shape: str = "round") -> None:
    existing = graph.nodes.get(identifier)
    if existing:
        existing.label = label
        existing.shape = shape  # type: ignore[assignment]
    else:
        graph.nodes[identifier] = Node(identifier, label, shape)  # type: ignore[arg-type]


def _direction(value: str) -> Direction:
    if value.upper() == "LR":
        return "right"
    if value.upper() == "RL":
        return "left"
    if value.upper() == "BT":
        return "up"
    return "down"
