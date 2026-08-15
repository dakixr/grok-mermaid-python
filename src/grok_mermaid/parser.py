"""A deliberately forgiving parser for the useful flowchart Mermaid subset."""

from __future__ import annotations

import re

from .art import clean_text
from .model import Direction, Edge, Graph, Node

_HEADER = re.compile(
    r"^\s*(?:graph|flowchart)\b\s*(?P<direction>TD|TB|BT|LR|RL)?(?:\s*%%.*)?$",
    re.IGNORECASE,
)
_SUBGRAPH = re.compile(r"^\s*subgraph\s+(?P<name>.+?)\s*$", re.IGNORECASE)
_NODE = re.compile(
    r"^\s*(?P<id>[A-Za-z_][\w.-]*)(?:\s*(?P<open>\[|\(|\{)(?P<label>.*)(?P<close>\]|\)|\}))?\s*$"
)
_LINK = re.compile(r"\s*(<-->|<--[ox]?|[ox]--[ox]?|--[ox]|-->|-\.->|==>|---)\s*")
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
    statements: list[str] = []
    for raw in source.splitlines():
        current: list[str] = []
        quote = False
        depth = 0
        index = 0
        while index < len(raw):
            character = raw[index]
            if character == '"' and (index == 0 or raw[index - 1] != "\\"):
                quote = not quote
            if not quote and raw[index : index + 2] == "%%":
                break
            if not quote and character in "[({":
                depth += 1
            elif not quote and character in "])}":
                depth = max(0, depth - 1)
            if not quote and depth == 0 and character == ";":
                statements.append("".join(current).strip())
                current = []
            else:
                current.append(character)
            index += 1
        statements.append("".join(current).strip())
    return statements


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
    line = re.sub(r":::[\w-]+(?=\s|<|--|-\.|==|$)", "", line)
    lowered = line.lower()
    if lowered.startswith(("classdef ", "class ", "style ", "linkstyle ", "click ")):
        return
    dotted_label = re.match(
        r"^(?P<left>.+?)\s*-\.\s*(?P<label>.+?)\s*\.->\s*(?P<right>.+)$",
        line,
    )
    if dotted_label:
        _add_cross_product(
            dotted_label.group("left"),
            dotted_label.group("right"),
            graph,
            group,
            link="-.->",
            label=clean_text(dotted_label.group("label")),
        )
        return
    labelled = _LABELLED_LINK.match(line)
    if labelled:
        if _add_cross_product(
            labelled.group("left"),
            labelled.group("right"),
            graph,
            group,
            link="-->",
            label=clean_text(labelled.group("label")),
        ):
            return

    parts = _LINK.split(line)
    if len(parts) == 1:
        if _node_from_token(parts[0], graph, group) is None:
            graph.warnings.append(f'dropped, unreadable statement: "{line}"')
        return
    left_nodes = _nodes_from_token(parts[0], graph, group)
    if not left_nodes:
        graph.warnings.append(f'dropped, does not start with a node: "{line}"')
        return
    for index in range(1, len(parts), 2):
        if index + 1 >= len(parts):
            graph.warnings.append(f'dropped, link has no target: "{line}"')
            return
        link, right_token = parts[index], parts[index + 1]
        label, right_token = _pipe_label(right_token)
        right_nodes = _nodes_from_token(right_token, graph, group)
        if not right_nodes:
            graph.warnings.append(f'dropped, link has no target: "{line}"')
            return
        reverse = link.startswith("<")
        for left in left_nodes:
            for right in right_nodes:
                graph.edges.append(
                    Edge(
                        right if reverse else left,
                        left if reverse else right,
                        label=clean_text(label or "") or None,
                        line="dotted"
                        if "." in link
                        else "thick"
                        if "=" in link
                        else "solid",
                        arrow=">" in link or "<" in link,
                    )
                )
        left_nodes = right_nodes


def _add_cross_product(
    left: str,
    right: str,
    graph: Graph,
    group: str | None,
    *,
    link: str,
    label: str | None,
) -> bool:
    left_nodes = _nodes_from_token(left, graph, group)
    right_nodes = _nodes_from_token(right, graph, group)
    if not left_nodes or not right_nodes:
        return False
    reverse = link.startswith("<")
    for source in left_nodes:
        for target in right_nodes:
            graph.edges.append(
                Edge(
                    target if reverse else source,
                    source if reverse else target,
                    label,
                    "dotted" if "." in link else "thick" if "=" in link else "solid",
                    ">" in link or "<" in link,
                )
            )
    return True


def _nodes_from_token(token: str, graph: Graph, group: str | None) -> list[str]:
    result = []
    for part in re.split(r"\s+&\s+", token.strip()):
        identifier = _node_from_token(part, graph, group)
        if identifier:
            result.append(identifier)
    return result


def _pipe_label(token: str) -> tuple[str | None, str]:
    stripped = token.lstrip()
    if not stripped.startswith("|"):
        return None, token
    end = stripped.find("|", 1)
    if end < 0:
        return None, token
    return stripped[1:end].strip() or None, stripped[end + 1 :]


def _node_from_token(token: str, graph: Graph, group: str | None) -> str | None:
    token = re.sub(r":::[\w-]+", "", token).strip()
    at_shape = re.match(
        r'^(?P<id>[A-Za-z_][\w.-]*)@\{.*?label\s*:\s*"(?P<label>[^"]*)".*$',
        token,
        re.I,
    )
    if at_shape:
        token = f'{at_shape.group("id")}["{at_shape.group("label")}"]'
    elif "@{" in token:
        incomplete_at_shape = re.match(
            r'^(?P<id>[A-Za-z_][\w.-]*)@\{.*?label\s*:\s*"?(?P<label>.*)$',
            token,
            re.I,
        )
        if incomplete_at_shape:
            identifier = incomplete_at_shape.group("id")
            label = clean_text(incomplete_at_shape.group("label")) or identifier
            graph.nodes.setdefault(identifier, Node(identifier, label))
            graph.warnings.append(
                f'node "{identifier}": attribute shape is missing its closing delimiter'
            )
            return identifier
    match = _NODE.match(token)
    if match is None:
        incomplete = re.match(
            r"^\s*(?P<id>[A-Za-z_][\w.-]*)\s*(?P<open>[({[])\s*(?P<label>.*)$",
            token,
        )
        if incomplete is None:
            return None
        identifier = incomplete.group("id")
        label = clean_text(incomplete.group("label"))
        shape = {"(": "round", "{": "diamond"}.get(incomplete.group("open"), "rect")
        graph.warnings.append(
            f'node "{identifier}": label is missing its closing delimiter'
        )
        graph.nodes.setdefault(
            identifier,
            Node(identifier, label or identifier, shape),  # type: ignore[arg-type]
        )
        return identifier
    identifier = match.group("id")
    label = match.group("label")
    shape = {"(": "round", "{": "diamond"}.get(match.group("open"), "rect")
    existing = graph.nodes.get(identifier)
    if existing is None:
        graph.nodes[identifier] = Node(
            identifier=identifier,
            label=clean_text(label if label is not None else identifier),
            shape=shape,  # type: ignore[arg-type]
            group=group,
        )
    elif label is not None:
        existing.label = clean_text(label)
        existing.shape = shape  # type: ignore[assignment]
    if group is not None and identifier not in graph.groups[group]:
        graph.groups[group].append(identifier)
    return identifier
