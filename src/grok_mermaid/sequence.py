"""Sequence-diagram parser and lifeline renderer."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .art import clean_text
from .layout import Canvas
from .width import cell_width

_MESSAGE = re.compile(
    r"^(?P<source>[\w.-]+?)\s*(?P<line>--|-)"
    r"(?P<head>>>|>|x|\))(?P<activate>[+-]?)\s*(?P<target>[\w.-]+)"
    r"\s*(?::\s*(?P<label>.*))?$",
    re.I,
)
_PARTICIPANT = re.compile(
    r"^(?:participant|actor)\s+(?P<id>[\w.-]+)(?:\s+as\s+(?P<label>.+))?$",
    re.I,
)
_NOTE = re.compile(r"^note\s+(?:over|left of|right of)\s+[^:]+:\s*(?P<label>.+)$", re.I)


@dataclass(frozen=True, slots=True)
class Message:
    source: str
    target: str
    label: str
    dotted: bool
    head: str


def render_sequence(source: str):
    lines = source.splitlines()
    if not lines or lines[0].strip().lower() != "sequencediagram":
        return None
    participants: dict[str, str] = {}
    messages: list[Message] = []
    annotations: list[str] = []
    warnings: list[str] = []
    autonumber = False
    number = 1
    for raw_line in lines[1:]:
        line = raw_line.strip()
        if not line or line.startswith("%%"):
            continue
        if line.lower() == "autonumber":
            autonumber = True
            continue
        participant = _PARTICIPANT.match(line)
        if participant:
            participants.setdefault(
                participant.group("id"),
                clean_text(participant.group("label") or participant.group("id")),
            )
            continue
        message = _MESSAGE.match(line)
        if message:
            source_id, target_id = message.group("source"), message.group("target")
            participants.setdefault(source_id, source_id)
            participants.setdefault(target_id, target_id)
            label = clean_text(message.group("label") or "")
            if autonumber:
                label = f"{number}. {label}".rstrip()
                number += 1
            messages.append(
                Message(
                    source_id,
                    target_id,
                    label,
                    message.group("line") == "--",
                    "×" if message.group("head").lower() == "x" else "▶",
                )
            )
            continue
        note = _NOTE.match(line)
        if note:
            annotations.append(f"Note: {clean_text(note.group('label'))}")
            continue
        lowered = line.lower()
        if lowered == "end" or lowered.startswith(
            (
                "loop ",
                "alt ",
                "else",
                "opt ",
                "par ",
                "and ",
                "critical ",
                "option ",
                "rect ",
                "box ",
            )
        ):
            if lowered != "end" and not lowered.startswith(("rect ", "box ")):
                annotations.append(clean_text(line))
            continue
        warnings.append(f'dropped, unreadable statement: "{line}"')
    if not participants:
        return None
    return _draw(participants, messages, annotations, warnings)


def _draw(
    participants: dict[str, str],
    messages: list[Message],
    annotations: list[str],
    warnings: list[str],
):
    identifiers = list(participants)
    box_widths = {
        identifier: max(5, cell_width(participants[identifier]) + 4)
        for identifier in identifiers
    }
    message_gap = max(
        4, max((cell_width(message.label) + 3 for message in messages), default=0)
    )
    positions: dict[str, tuple[int, int]] = {}
    cursor = 1
    for identifier in identifiers:
        width = box_widths[identifier]
        positions[identifier] = (cursor, width)
        cursor += width + message_gap
    body_start = 4
    body_height = max(1, len(messages) * 3 + len(annotations))
    footer_y = body_start + body_height + 1
    canvas = Canvas(max(1, cursor - message_gap + 1), footer_y + 4)
    for identifier in identifiers:
        x, width = positions[identifier]
        center = x + width // 2
        canvas.vertical(center, 3, footer_y, "│")
    for identifier in identifiers:
        x, width = positions[identifier]
        _participant_box(canvas, x, 0, width, participants[identifier], top=True)
        _participant_box(
            canvas, x, footer_y, width, participants[identifier], top=False
        )
    y = body_start
    for message in messages:
        _message(canvas, positions, message, y)
        y += 3
    for annotation in annotations:
        canvas.text(1, y, annotation)
        y += 1
    return canvas.art(warnings)


def _participant_box(
    canvas: Canvas, x: int, y: int, width: int, label: str, *, top: bool
) -> None:
    canvas.text(x, y, "┌" + "─" * (width - 2) + "┐")
    padding = width - 2 - cell_width(label)
    canvas.text(
        x,
        y + 1,
        "│" + " " * (padding // 2) + label + " " * (padding - padding // 2) + "│",
    )
    center = width // 2
    if top:
        bottom = list("└" + "─" * (width - 2) + "┘")
        bottom[center] = "┬"
        canvas.text(x, y + 2, "".join(bottom))
    else:
        upper = list("┌" + "─" * (width - 2) + "┐")
        upper[center] = "┴"
        canvas.text(x, y, "".join(upper))
        canvas.text(x, y + 2, "└" + "─" * (width - 2) + "┘")


def _message(
    canvas: Canvas,
    positions: dict[str, tuple[int, int]],
    message: Message,
    y: int,
) -> None:
    source = positions[message.source][0] + positions[message.source][1] // 2
    target = positions[message.target][0] + positions[message.target][1] // 2
    if source == target:
        canvas.text(source + 1, y, message.label)
        canvas.text(source, y + 1, "├──┐")
        canvas.text(source, y + 2, "│◀─┘")
        return
    left, right = sorted((source, target))
    label_x = left + max(0, (right - left - cell_width(message.label)) // 2)
    canvas.text(label_x, y, message.label)
    stroke = "╌" if message.dotted else "─"
    canvas.horizontal(left, right, y + 1, stroke)
    if source < target:
        canvas.put(left, y + 1, "├")
        canvas.put(right, y + 1, message.head)
    else:
        canvas.put(right, y + 1, "┤")
        canvas.put(left, y + 1, "◀" if message.head == "▶" else message.head)
