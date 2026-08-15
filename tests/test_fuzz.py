"""Deterministic hostile-input sweeps for crash and output invariants."""

from __future__ import annotations

import random
from concurrent.futures import ThreadPoolExecutor

import pytest

from grok_mermaid import render, source_box
from grok_mermaid.width import cell_width

LABELS = [
    "plain",
    "日本語",
    "👨‍👩‍👧",
    "e\u0301",
    "a < b",
    "semi; colon",
    "tab\there",
    "**bold**",
    "x" * 80,
]


def test_deterministic_valid_source_sweep() -> None:
    randomizer = random.Random(987654321)
    sources: list[str] = []
    for index in range(100):
        left, right = randomizer.sample(LABELS, 2)
        sources.extend(
            [
                f'flowchart LR\n A["{left}"] --> B["{right}"]',
                f"stateDiagram-v2\n A --> B: {left}",
                f"classDiagram\n class A {{\n +{left}\n }}\n A --> B",
                f"erDiagram\n A ||--o{{ B : {left}",
                f"sequenceDiagram\n A->>B: {left}",
                f'pie\n "{left}" : {index + 1}\n "{right}" : 2',
                f"mindmap\n root\n  {left}\n  {right}",
                f"timeline\n {index} : {left} : {right}",
                f'gitGraph\n commit id: "c{index}"',
            ]
        )

    for source in sources:
        art = render(source)
        assert art is not None, source
        _assert_invariants(art)


def test_parallel_renders_have_isolated_deterministic_contexts() -> None:
    sources = [
        f'flowchart LR\n A["worker {index}"] --> B["done {index}"]'
        for index in range(24)
    ]
    expected = [render(source) for source in sources]
    with ThreadPoolExecutor(max_workers=8) as pool:
        actual = list(pool.map(render, sources))
    assert actual == expected


@pytest.mark.parametrize("width", [1, 2, 10, 20, 80])
def test_source_box_hostile_widths(width: int) -> None:
    sources = ["", "\x00\x1b", "日本語\n👨‍👩‍👧", "x" * 500, "a\tb\n" * 20]
    for source in sources:
        art = source_box(source, width)
        _assert_invariants(art)


def _assert_invariants(art) -> None:
    assert art.width == max((cell_width(line) for line in art.plain), default=0)
    assert len(art.plain) == len(art.styled)
    for line, spans in zip(art.plain, art.styled, strict=True):
        assert "".join(span.text for span in spans) == line
