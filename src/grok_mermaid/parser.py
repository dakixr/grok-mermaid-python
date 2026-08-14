"""A deliberately forgiving parser for the useful flowchart Mermaid subset."""

from __future__ import annotations

import re

from .model import Direction, Edge, Graph, Node

_HEADER = re.compile(
    r"^\s*(?:graph|flowchart)\b\s*(?P<direction>TD|TB|BT|LR|RL)?\s*$",
    re.IGNORECASE,
)
_SUBGRAPH = re.compile(r"^\s*subgraph\s+(?P<name>.+?)\s*$", re.IGNORECASE)
_NODE = re.compile(
    r"^\s*(?P<id>[A-Za-z_][\w.-]*)(?:\s*(?P<open>\[|\(|\{)(?P<label>.*)(?P<close>\]|\)|\}))?\s*$"
)
_LINK = re.compile(r"\s*(-->|-\.->|==>|---)\s*")
_LABELLED_LINK = re.compile(
    r"^\s*(?P<left>.+?)\s*--\s*(?P<label>[^-][\s\S]*?)\s*-->\s*(?P<right>.+?)\s*$"
)


def parse_flowchart(source: str) -> Graph | None:
    """Parse a Mermaid ``graph`` or ``flowchart`` block.

    Mermaid permits a useful amount of incomplete source while it is being
    typed. This parser follows that convention: it returns the usable graph and
    records lines it could not understand in ``warnings``.
    """

    lines = _source_lines(source)
    if not lines:
        return None
    header = _HEADER.match(lines[0])
    if header is None:
        return None
    direction = _direction(header.group("direction"))
    graph = Graph(direction=direction, nodes={}, edges=[], groups={}, warnings=[])
    current_group: str | None = None
    for line in lines[1:]:
        if not line or line.startswith("%%"):
            continue
        subgraph = _SUBGRAPH.match(line)
        if subgraph:
            current_group = _subgraph_name(subgraph.group("name"))
            graph.groups.setdefault(current_group, [])
            continue
        if line.strip().lower() == "end":
            current_group = None
            continue
        if line.strip().lower().startswith("direction "):
            maybe_direction = line.strip().split(maxsplit=1)[1]
            direction = _direction(maybe_direction)
            if current_group is None:
                graph.direction = direction
            continue
        _parse_statement(line, graph, current_group)
    return graph if graph.nodes else None


def _source_lines(source: str) -> list[str]:
    return [line.strip() for raw in source.splitlines() for line in raw.split(";")]


def _direction(value: str | None) -> Direction:
    return {
        "BT": "up",
        "LR": "right",
        "RL": "left",
    }.get((value or "TD").upper(), "down")  # type: ignore[return-value]


def _subgraph_name(value: str) -> str:
    match = _NODE.match(value)
    if match and match.group("label"):
        return match.group("label").strip()
    return value.strip().strip('"')


def _parse_statement(line: str, graph: Graph, group: str | None) -> None:
    labelled = _LABELLED_LINK.match(line)
    if labelled:
        source = _node_from_token(labelled.group("left"), graph, group)
        target = _node_from_token(labelled.group("right"), graph, group)
        if source and target:
            graph.edges.append(Edge(source, target, labelled.group("label").strip()))
            return

    parts = _LINK.split(line)
    if len(parts) == 1:
        if _node_from_token(parts[0], graph, group) is None:
            graph.warnings.append(f'dropped, unreadable statement: "{line}"')
        return
    left = _node_from_token(parts[0], graph, group)
    if left is None:
        graph.warnings.append(f'dropped, does not start with a node: "{line}"')
        return
    for index in range(1, len(parts), 2):
        if index + 1 >= len(parts):
            graph.warnings.append(f'dropped, link has no target: "{line}"')
            return
        link, right_token = parts[index], parts[index + 1]
        label, right_token = _pipe_label(right_token)
        right = _node_from_token(right_token, graph, group)
        if right is None:
            graph.warnings.append(f'dropped, link has no target: "{line}"')
            return
        graph.edges.append(
            Edge(
                left,
                right,
                label=label,
                line="dotted"
                if link == "-.->"
                else "thick"
                if link == "==>"
                else "solid",
                arrow=link != "---",
            )
        )
        left = right


def _pipe_label(token: str) -> tuple[str | None, str]:
    stripped = token.lstrip()
    if not stripped.startswith("|"):
        return None, token
    end = stripped.find("|", 1)
    if end < 0:
        return None, token
    return stripped[1:end].strip() or None, stripped[end + 1 :]


def _node_from_token(token: str, graph: Graph, group: str | None) -> str | None:
    match = _NODE.match(token)
    if match is None:
        return None
    identifier = match.group("id")
    label = match.group("label")
    shape = {"(": "round", "{": "diamond"}.get(match.group("open"), "rect")
    existing = graph.nodes.get(identifier)
    if existing is None:
        graph.nodes[identifier] = Node(
            identifier=identifier,
            label=(label if label is not None else identifier).strip().strip('"'),
            shape=shape,  # type: ignore[arg-type]
            group=group,
        )
    elif label is not None:
        existing.label = label.strip().strip('"')
        existing.shape = shape  # type: ignore[assignment]
    if group is not None and identifier not in graph.groups[group]:
        graph.groups[group].append(identifier)
    return identifier
