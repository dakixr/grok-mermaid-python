"""Class-diagram parser and terminal block renderer."""

from __future__ import annotations

import re
from typing import TypedDict

from .art import box_lines, clean_text
from .relations import Relation, ranked_blocks

_RELATION = re.compile(
    r'^(?P<left>[\w.~]+)(?:\s+"(?P<leftcard>[^"]+)")?\s*'
    r"(?P<link><\|--|<\|\.\.|\*--|o--|-->|\.\.>|--|\.\.)\s*"
    r'(?:"(?P<rightcard>[^"]+)"\s+)?(?P<right>[\w.~]+)'
    r"(?:\s*:\s*(?P<label>.+))?$"
)


class ClassInfo(TypedDict):
    attributes: list[str]
    methods: list[str]
    annotation: str


def render_class(source: str):
    lines = source.splitlines()
    if not lines or lines[0].strip().lower() != "classdiagram":
        return None
    classes: dict[str, ClassInfo] = {}
    relations: list[Relation] = []
    warnings: list[str] = []
    direction = "down"
    index = 1
    while index < len(lines):
        line = lines[index].strip()
        index += 1
        if not line or line.startswith("%%"):
            continue
        if line.lower().startswith("direction "):
            direction = _direction(line.split(maxsplit=1)[1])
            continue
        if line.lower().startswith("class "):
            declaration = line[6:].strip()
            identifier = declaration.split("{", 1)[0].strip()
            entry = _class(classes, identifier)
            if "{" in line:
                members: list[str] = []
                while index < len(lines) and lines[index].strip() != "}":
                    member = clean_text(lines[index])
                    if member:
                        members.append(member)
                    index += 1
                index += index < len(lines)
                _add_members(entry, members)
            continue
        if line.startswith("<<") and ">>" in line:
            annotation, identifier = line[2:].split(">>", 1)
            _class(classes, identifier.strip())["annotation"] = annotation.strip()
            continue
        relation = _RELATION.match(line)
        if relation:
            left, right = relation.group("left"), relation.group("right")
            _class(classes, left)
            _class(classes, right)
            link = relation.group("link")
            label = " ".join(
                value
                for value in (
                    relation.group("leftcard"),
                    clean_text(relation.group("label") or ""),
                    relation.group("rightcard"),
                )
                if value
            )
            relations.append(Relation(left, right, label, "." in link, _head(link)))
            continue
        if ":" in line:
            identifier, member = line.split(":", 1)
            _add_members(_class(classes, identifier.strip()), [clean_text(member)])
            continue
        if re.fullmatch(r"[\w.~]+", line):
            _class(classes, line)
        else:
            warnings.append(f'dropped, unreadable statement: "{line}"')
    blocks = {
        identifier: _class_box(identifier, entry)
        for identifier, entry in classes.items()
    }
    return (
        ranked_blocks(blocks, relations, direction=direction, warnings=warnings)
        if blocks
        else None
    )


def _class(classes: dict[str, ClassInfo], identifier: str) -> ClassInfo:
    return classes.setdefault(
        identifier, {"attributes": [], "methods": [], "annotation": ""}
    )


def _add_members(entry: ClassInfo, members: list[str]) -> None:
    for member in members:
        bucket = "methods" if "(" in member else "attributes"
        values = entry["methods"] if bucket == "methods" else entry["attributes"]
        if len(values) < 8:
            values.append(member)


def _class_box(identifier: str, entry: ClassInfo) -> list[str]:
    annotation = str(entry["annotation"])
    title = identifier.replace("~", "<", 1).replace("~", ">", 1)
    if annotation:
        title = f"«{annotation}»\n{title}"
    title_lines = title.splitlines()
    sections = [entry["attributes"], entry["methods"]]
    lines = box_lines(
        title_lines[-1], [list(section) for section in sections if section]
    )
    if len(title_lines) > 1:
        width = len(lines[0]) - 2
        lines.insert(1, "│" + title_lines[0].center(width) + "│")
    return lines


def _direction(value: str) -> str:
    return {"LR": "right", "RL": "left", "BT": "up"}.get(value.upper(), "down")


def _head(link: str) -> str:
    if "<|" in link:
        return "△"
    if "*" in link:
        return "◆"
    if "o" in link:
        return "◇"
    return "▼"
