"""Mask-based styled terminal canvas ported from grok-mermaid v0.2.2."""

from __future__ import annotations

from .model import MermaidArt, Span, SpanClass
from .width import measured

CONT = "\0"
U, D, L, R = 1, 2, 4, 8
STY_DOT, STY_THICK, STY_SOLID = 1, 2, 4


class Canvas:
    def __init__(self, width: int, height: int) -> None:
        self.w, self.h = width, height
        size = width * height
        self.ch = [" "] * size
        self.cls: list[SpanClass] = ["none"] * size
        self.mask = [0] * size
        self.style = [0] * size
        self.occupied = [0] * size
        self.cur_style = STY_SOLID

    def idx(self, x: int, y: int) -> int:
        return y * self.w + x

    def inside(self, x: int, y: int) -> bool:
        return 0 <= x < self.w and 0 <= y < self.h

    def set(self, x: int, y: int, character: str, cls: SpanClass) -> None:
        if not self.inside(x, y):
            return
        index = self.idx(x, y)
        self.ch[index], self.cls[index] = character, cls

    def add_bits(self, x: int, y: int, bits: int, cls: SpanClass = "edge") -> None:
        if not self.inside(x, y):
            return
        index = self.idx(x, y)
        if self.occupied[index]:
            return
        self.mask[index] |= bits
        self.style[index] |= self.cur_style
        if self.cls[index] != "border":
            self.cls[index] = cls

    def blit(self, sub: Canvas, offset_x: int, offset_y: int) -> None:
        for source_y in range(sub.h):
            for source_x in range(sub.w):
                x, y = offset_x + source_x, offset_y + source_y
                if not self.inside(x, y):
                    continue
                source = sub.idx(source_x, source_y)
                target = self.idx(x, y)
                self.ch[target] = sub.ch[source]
                self.cls[target] = sub.cls[source]
                self.style[target] = sub.style[source]
                self.occupied[target] = 1

    def junction(self, x: int, y: int, bits: int) -> None:
        if not self.inside(x, y):
            return
        index = self.idx(x, y)
        self.mask[index] |= bits
        if self.cls[index] != "border":
            self.cls[index] = "edge"

    def seg_v(self, x: int, y0: int, y1: int) -> None:
        start, end = sorted((y0, y1))
        for y in range(start, end + 1):
            bits = (U if y > start else 0) | (D if y < end else 0)
            self.add_bits(x, y, bits)

    def seg_h(self, y: int, x0: int, x1: int) -> None:
        start, end = sorted((x0, x1))
        for x in range(start, end + 1):
            bits = (L if x > start else 0) | (R if x < end else 0)
            self.add_bits(x, y, bits)

    def finalize_mask(self) -> None:
        for index, mask in enumerate(self.mask):
            if mask and self.ch[index] == " ":
                character = mask_char(mask)
                self.ch[index] = (
                    dotted_char(character)
                    if self.style[index] == STY_DOT
                    else thick_char(character)
                    if self.style[index] == STY_THICK
                    else character
                )

    def flip_vertical(self) -> None:
        for y in range(self.h // 2):
            other_y = self.h - 1 - y
            for x in range(self.w):
                first, second = self.idx(x, y), self.idx(x, other_y)
                self.ch[first], self.ch[second] = self.ch[second], self.ch[first]
                self.cls[first], self.cls[second] = self.cls[second], self.cls[first]
        self.ch = [flip_glyph_v(character) for character in self.ch]

    def flip_horizontal(self) -> None:
        for y in range(self.h):
            for x in range(self.w // 2):
                other_x = self.w - 1 - x
                first, second = self.idx(x, y), self.idx(other_x, y)
                self.ch[first], self.ch[second] = self.ch[second], self.ch[first]
                self.cls[first], self.cls[second] = self.cls[second], self.cls[first]
        self.ch = [flip_glyph_h(character) for character in self.ch]
        for y in range(self.h):
            x = 0
            while x < self.w:
                cls = self.cls[self.idx(x, y)]
                if cls in {"text", "edgeLabel"}:
                    start = x
                    while x < self.w and self.cls[self.idx(x, y)] == cls:
                        x += 1
                    row_start = self.idx(start, y)
                    row_end = self.idx(x, y)
                    self.ch[row_start:row_end] = reversed(self.ch[row_start:row_end])
                else:
                    x += 1

    def to_art(self, warnings: list[str] | None = None) -> MermaidArt:
        plain: list[str] = []
        styled: list[list[Span]] = []
        width = 0
        for y in range(self.h):
            last = 0
            for x in range(self.w - 1, -1, -1):
                if self.ch[self.idx(x, y)] != " ":
                    last = x + 1
                    break
            width = max(width, last)
            spans: list[Span] = []
            plain_row = ""
            run = ""
            run_cls: SpanClass = "none"
            for x in range(last):
                index = self.idx(x, y)
                character = self.ch[index]
                if character == CONT:
                    continue
                cls = self.cls[index]
                plain_row += character
                if cls != run_cls and run:
                    spans.append(Span(run, run_cls))
                    run = ""
                run_cls = cls
                run += character
            if run:
                spans.append(Span(run, run_cls))
            plain.append(plain_row.rstrip(" "))
            styled.append(spans)
        first = next((index for index, row in enumerate(plain) if row), len(plain))
        end = len(plain)
        while end > first and not plain[end - 1]:
            end -= 1
        return MermaidArt(
            plain[first:end], styled[first:end], width, list(warnings or [])
        )


def draw_text(canvas: Canvas, text: str, x: int, y: int, cls: SpanClass) -> None:
    cursor = x
    for cluster, width in measured(text):
        if width == 0:
            continue
        canvas.set(cursor, y, cluster, cls)
        for offset in range(1, width):
            canvas.set(cursor + offset, y, CONT, cls)
        cursor += width


def draw_text_over_edges(
    canvas: Canvas, text: str, x: int, y: int, cls: SpanClass
) -> None:
    cursor = x
    for cluster, width in measured(text):
        if width == 0:
            continue
        for offset in range(width):
            if canvas.inside(cursor + offset, y):
                canvas.mask[canvas.idx(cursor + offset, y)] = 0
            canvas.set(cursor + offset, y, cluster if offset == 0 else CONT, cls)
        cursor += width


def mask_char(mask: int) -> str:
    return {
        0: " ",
        U: "│",
        D: "│",
        U | D: "│",
        L: "─",
        R: "─",
        L | R: "─",
        D | R: "┌",
        D | L: "┐",
        U | R: "└",
        U | L: "┘",
        U | D | R: "├",
        U | D | L: "┤",
        D | L | R: "┬",
        U | L | R: "┴",
    }.get(mask, "┼")


_DOTTED = {"─": "╌", "│": "╎"}
_THICK = dict(zip("─│┌┐└┘├┤┬┴┼", "━┃┏┓┗┛┣┫┳┻╋", strict=True))
_FLIP_V = dict(zip("┌└┐┘┏┗┓┛╭╰╮╯┬┴┳┻▼▲▽△", "└┌┘┐┗┏┛┓╰╭╯╮┴┬┻┳▲▼△▽", strict=True))
_FLIP_H = dict(zip("┌┐└┘┏┓┗┛╭╮╰╯├┤┣┫▶◄▷◁", "┐┌┘└┓┏┛┗╮╭╯╰┤├┫┣◄▶◁▷", strict=True))


def dotted_char(character: str) -> str:
    return _DOTTED.get(character, character)


def thick_char(character: str) -> str:
    return _THICK.get(character, character)


def flip_glyph_v(character: str) -> str:
    return _FLIP_V.get(character, character)


def flip_glyph_h(character: str) -> str:
    return _FLIP_H.get(character, character)
