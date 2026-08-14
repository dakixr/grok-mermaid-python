"""Public data structures for terminal Mermaid art."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

SpanClass = Literal["border", "text", "edge", "edge_label", "title", "none"]
Direction = Literal["down", "up", "right", "left"]
Shape = Literal["rect", "round", "diamond"]
LineKind = Literal["solid", "dotted", "thick"]


@dataclass(frozen=True, slots=True)
class Span:
    """One styled run in a diagram row."""

    text: str
    cls: SpanClass


@dataclass(frozen=True, slots=True)
class MermaidArt:
    """Unicode diagram output and metadata for a terminal renderer."""

    plain: list[str]
    styled: list[list[Span]]
    width: int
    warnings: list[str]


@dataclass(slots=True)
class Node:
    identifier: str
    label: str
    shape: Shape = "rect"
    group: str | None = None


@dataclass(frozen=True, slots=True)
class Edge:
    source: str
    target: str
    label: str | None = None
    line: LineKind = "solid"
    arrow: bool = True


@dataclass(slots=True)
class Graph:
    direction: Direction
    nodes: dict[str, Node]
    edges: list[Edge]
    groups: dict[str, list[str]]
    warnings: list[str]
