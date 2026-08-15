"""Differential contract captured from the published grok-mermaid v0.2.2."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from grok_mermaid import MermaidArt, diagram_kind, render, source_box

FIXTURE = Path(__file__).with_name("fixtures") / "v022_corpus.json"


def _art_dict(art: MermaidArt | None) -> dict[str, object] | None:
    if art is None:
        return None
    return {
        "plain": art.plain,
        "styled": [
            [{"text": span.text, "cls": span.cls} for span in row] for row in art.styled
        ],
        "width": art.width,
        "warnings": art.warnings,
    }


CASES = json.loads(FIXTURE.read_text())
SOURCE_BOX_CASES = json.loads(FIXTURE.with_name("v022_source_box.json").read_text())


def test_fixture_proves_the_declared_parity_and_superset_counts() -> None:
    assert len(CASES) == 141
    assert sum(case["art"] is not None for case in CASES) == 129
    additional = sum(
        case["art"] is None and render(str(case["source"])) is not None
        for case in CASES
    )
    assert additional == 9


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_v022_public_rendering_parity(case: dict[str, object]) -> None:
    source = str(case["source"])
    assert diagram_kind(source) == case["kind"]
    expected = case["art"]
    actual = _art_dict(render(source))
    if expected is not None:
        assert actual == expected
    # A Python-only result for a v0.2.2 refusal is an intentional superset.


@pytest.mark.parametrize("case", SOURCE_BOX_CASES, ids=lambda case: case["id"])
def test_v022_source_box_parity(case: dict[str, object]) -> None:
    max_width = case["max_width"]
    actual = source_box(
        str(case["source"]), None if max_width is None else int(str(max_width))
    )
    assert _art_dict(actual) == case["art"]
