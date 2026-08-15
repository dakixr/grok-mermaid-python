"""Small, deterministic Unicode layout engine for parsed flowcharts."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .model import Edge, Graph, MermaidArt, Node
from .width import cell_width, graphemes, pad_cells


@dataclass(frozen=True, slots=True)
class Box:
    x: int
    y: int
    width: int
    height: int
    node: Node

    @property
    def center_x(self) -> int:
        return self.x + self.width // 2

    @property
    def center_y(self) -> int:
        return self.y + self.height // 2


class Canvas:
    """A sparse grid whose empty continuation cells keep wide text aligned."""

    def __init__(self, width: int, height: int) -> None:
        self.cells = [[" " for _ in range(width)] for _ in range(height)]

    @property
    def width(self) -> int:
        return len(self.cells[0]) if self.cells else 0

    @property
    def height(self) -> int:
        return len(self.cells)

    def put(self, x: int, y: int, character: str) -> None:
        if not (0 <= x < self.width and 0 <= y < self.height):
            return
        self.cells[y][x] = character

    def text(self, x: int, y: int, text: str) -> None:
        for character in graphemes(text):
            if x >= self.width:
                return
            self.put(x, y, character)
            if cell_width(character) == 2 and x + 1 < self.width:
                self.put(x + 1, y, "")
            x += cell_width(character)

    def horizontal(self, left: int, right: int, y: int, character: str) -> None:
        for x in range(max(0, left), min(self.width, right + 1)):
            self.put(x, y, character)

    def vertical(self, x: int, top: int, bottom: int, character: str) -> None:
        for y in range(max(0, top), min(self.height, bottom + 1)):
            self.put(x, y, character)

    def art(self, warnings: list[str]) -> MermaidArt:
        from .art import art_from_lines

        first_row = next(
            (
                y
                for y, row in enumerate(self.cells)
                if any(cell not in {" ", ""} for cell in row)
            ),
            0,
        )
        last_row = next(
            (
                y
                for y in range(self.height - 1, -1, -1)
                if any(cell not in {" ", ""} for cell in self.cells[y])
            ),
            -1,
        )
        if last_row < first_row:
            return MermaidArt([], [], 0, warnings)
        first_col = min(
            x
            for row in self.cells[first_row : last_row + 1]
            for x, character in enumerate(row)
            if character not in {" ", ""}
        )
        last_col = max(
            x
            for row in self.cells[first_row : last_row + 1]
            for x, character in enumerate(row)
            if character not in {" ", ""}
        )
        plain = [
            "".join(row[first_col : last_col + 1]).rstrip()
            for row in self.cells[first_row : last_row + 1]
        ]
        return art_from_lines(plain, warnings)


def layout(graph: Graph) -> MermaidArt:
    """Lay out a parsed graph in its declared primary direction."""

    ranks = _ranks(graph)
    grouped: dict[int, list[Node]] = defaultdict(list)
    for node in graph.nodes.values():
        grouped[ranks[node.identifier]].append(node)
    horizontal = graph.direction in {"right", "left"}
    label_gap = _label_gap(graph.edges) if horizontal else 4
    boxes = _boxes(grouped, horizontal=horizontal, label_gap=label_gap)
    boxes = _reflect(boxes, graph.direction)
    canvas_width = max((box.x + box.width for box in boxes.values()), default=0) + 4
    canvas_height = max((box.y + box.height for box in boxes.values()), default=0) + 4
    canvas = Canvas(canvas_width, canvas_height)
    _draw_groups(canvas, graph, boxes)
    for box in boxes.values():
        _draw_box(canvas, box)
    for edge in graph.edges:
        _draw_edge(
            canvas, boxes[edge.source], boxes[edge.target], edge, graph.direction
        )
    return canvas.art(graph.warnings)


def _ranks(graph: Graph) -> dict[str, int]:
    incoming: dict[str, list[str]] = defaultdict(list)
    for edge in graph.edges:
        if edge.source != edge.target:
            incoming[edge.target].append(edge.source)
    ranks: dict[str, int] = {}

    def rank(identifier: str, visiting: set[str]) -> int:
        if identifier in ranks:
            return ranks[identifier]
        if identifier in visiting:
            return 0
        visiting.add(identifier)
        value = max(
            (rank(parent, visiting) + 1 for parent in incoming[identifier]), default=0
        )
        visiting.remove(identifier)
        ranks[identifier] = value
        return value

    for identifier in graph.nodes:
        rank(identifier, set())
    return ranks


def _node_size(node: Node) -> tuple[int, int]:
    label_width = max(1, cell_width(node.label))
    return label_width + (6 if node.shape == "diamond" else 4), 3


def _boxes(
    grouped: dict[int, list[Node]], *, horizontal: bool, label_gap: int
) -> dict[str, Box]:
    rank_sizes: dict[int, tuple[int, int]] = {}
    for rank, nodes in grouped.items():
        sizes = [_node_size(node) for node in nodes]
        if horizontal:
            rank_sizes[rank] = (
                max(width for width, _ in sizes),
                sum(height for _, height in sizes) + 2 * (len(sizes) - 1),
            )
        else:
            rank_sizes[rank] = (
                sum(width for width, _ in sizes) + 4 * (len(sizes) - 1),
                max(height for _, height in sizes),
            )
    positions: dict[int, int] = {}
    cursor = 3
    for rank in sorted(grouped):
        positions[rank] = cursor
        cursor += rank_sizes[rank][0 if horizontal else 1] + label_gap
    boxes: dict[str, Box] = {}
    max_cross = max(
        (height if horizontal else width for width, height in rank_sizes.values()),
        default=0,
    )
    for rank, nodes in grouped.items():
        rank_cross = rank_sizes[rank][1 if horizontal else 0]
        cross_cursor = 3 + (max_cross - rank_cross) // 2
        for node in nodes:
            width, height = _node_size(node)
            x, y = (
                (positions[rank], cross_cursor)
                if horizontal
                else (cross_cursor, positions[rank])
            )
            boxes[node.identifier] = Box(x, y, width, height, node)
            cross_cursor += (height + 2) if horizontal else (width + 4)
    return boxes


def _label_gap(edges: list[Edge]) -> int:
    return max(4, max((cell_width(edge.label or "") + 4 for edge in edges), default=0))


def _reflect(boxes: dict[str, Box], direction: str) -> dict[str, Box]:
    if direction not in {"left", "up"}:
        return boxes
    extent = max(
        (
            box.x + box.width if direction == "left" else box.y + box.height
            for box in boxes.values()
        ),
        default=0,
    )
    reflected: dict[str, Box] = {}
    for identifier, box in boxes.items():
        if direction == "left":
            reflected[identifier] = Box(
                extent - box.x - box.width + 3, box.y, box.width, box.height, box.node
            )
        else:
            reflected[identifier] = Box(
                box.x, extent - box.y - box.height + 3, box.width, box.height, box.node
            )
    return reflected


def _draw_groups(canvas: Canvas, graph: Graph, boxes: dict[str, Box]) -> None:
    for group, members in graph.groups.items():
        contained = [boxes[identifier] for identifier in members if identifier in boxes]
        if not contained:
            continue
        left = max(0, min(box.x for box in contained) - 2)
        right = min(
            canvas.width - 1, max(box.x + box.width - 1 for box in contained) + 2
        )
        top = max(0, min(box.y for box in contained) - 1)
        bottom = min(
            canvas.height - 1, max(box.y + box.height - 1 for box in contained) + 1
        )
        canvas.horizontal(left + 1, right - 1, top, "─")
        canvas.horizontal(left + 1, right - 1, bottom, "─")
        canvas.vertical(left, top + 1, bottom - 1, "│")
        canvas.vertical(right, top + 1, bottom - 1, "│")
        for x, y, character in (
            (left, top, "┌"),
            (right, top, "┐"),
            (left, bottom, "└"),
            (right, bottom, "┘"),
        ):
            canvas.put(x, y, character)
        canvas.text(left + 2, top, f" {group} ")


def _draw_box(canvas: Canvas, box: Box) -> None:
    x, y, width, height = box.x, box.y, box.width, box.height
    if box.node.shape == "round":
        corners = ("╭", "╮", "╰", "╯")
    elif box.node.shape == "diamond":
        corners = ("╱", "╲", "╲", "╱")
    else:
        corners = ("┌", "┐", "└", "┘")
    canvas.horizontal(x + 1, x + width - 2, y, "─")
    canvas.horizontal(x + 1, x + width - 2, y + height - 1, "─")
    canvas.vertical(x, y + 1, y + height - 2, "│")
    canvas.vertical(x + width - 1, y + 1, y + height - 2, "│")
    for offset_x, offset_y, character in (
        (0, 0, corners[0]),
        (width - 1, 0, corners[1]),
        (0, height - 1, corners[2]),
        (width - 1, height - 1, corners[3]),
    ):
        canvas.put(x + offset_x, y + offset_y, character)
    inner_width = width - 2
    canvas.text(x + 1, y + 1, pad_cells(f" {box.node.label} ", inner_width))


def _draw_edge(
    canvas: Canvas, source: Box, target: Box, edge: Edge, direction: str
) -> None:
    if direction in {"right", "left"}:
        _draw_horizontal_edge(canvas, source, target, edge, direction)
    else:
        _draw_vertical_edge(canvas, source, target, edge, direction)


def _draw_horizontal_edge(
    canvas: Canvas, source: Box, target: Box, edge: Edge, direction: str
) -> None:
    source_x = source.x + source.width - 1 if direction == "right" else source.x
    target_x = target.x if direction == "right" else target.x + target.width - 1
    start_y, end_y = source.center_y, target.center_y
    step = 1 if direction == "right" else -1
    stroke = "┄" if edge.line == "dotted" else "═" if edge.line == "thick" else "─"
    canvas.put(source_x, start_y, "├" if direction == "right" else "┤")
    midpoint = source_x + step * max(2, abs(target_x - source_x) // 2)
    canvas.horizontal(
        min(source_x + step, midpoint), max(source_x + step, midpoint), start_y, stroke
    )
    if start_y != end_y:
        canvas.put(midpoint, start_y, "┐" if end_y > start_y else "┘")
        canvas.vertical(midpoint, min(start_y, end_y), max(start_y, end_y), "│")
        canvas.put(midpoint, end_y, "└" if end_y > start_y else "┌")
    canvas.horizontal(
        min(midpoint + step, target_x - step),
        max(midpoint + step, target_x - step),
        end_y,
        stroke,
    )
    if edge.label:
        canvas.text(
            midpoint - cell_width(edge.label) // 2, max(0, end_y - 1), edge.label
        )
    if edge.arrow:
        canvas.put(target_x - step, end_y, "▶" if direction == "right" else "◀")


def _draw_vertical_edge(
    canvas: Canvas, source: Box, target: Box, edge: Edge, direction: str
) -> None:
    source_y = source.y + source.height - 1 if direction == "down" else source.y
    target_y = target.y if direction == "down" else target.y + target.height - 1
    start_x, end_x = source.center_x, target.center_x
    step = 1 if direction == "down" else -1
    stroke = "┆" if edge.line == "dotted" else "║" if edge.line == "thick" else "│"
    canvas.put(start_x, source_y, "┬" if direction == "down" else "┴")
    midpoint = source_y + step * max(2, abs(target_y - source_y) // 2)
    canvas.vertical(
        start_x, min(source_y + step, midpoint), max(source_y + step, midpoint), stroke
    )
    if start_x != end_x:
        canvas.put(start_x, midpoint, "└" if end_x > start_x else "┘")
        canvas.horizontal(min(start_x, end_x), max(start_x, end_x), midpoint, "─")
        canvas.put(end_x, midpoint, "┐" if end_x > start_x else "┌")
    canvas.vertical(
        end_x,
        min(midpoint + step, target_y - step),
        max(midpoint + step, target_y - step),
        stroke,
    )
    if edge.label:
        # Keep a label off the routing row: that row may contain a bend and a
        # label there would turn a clean connector into a malformed box edge.
        canvas.text(end_x + 1, max(source_y + step, midpoint - step), edge.label)
    if edge.arrow:
        canvas.put(end_x, target_y - step, "▼" if direction == "down" else "▲")
