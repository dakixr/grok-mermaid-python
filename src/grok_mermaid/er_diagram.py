"""Entity-relationship diagram parser."""

from __future__ import annotations

import re

from .art import box_lines, clean_text
from .relations import Relation, ranked_blocks

_ENTITY = r'[\w.-]+(?:\[(?:"[^"]+"|[^]]+)\])?'
_RELATION = re.compile(
    rf"^(?P<left>{_ENTITY})\s+(?P<leftcard>[|o}}{{]+)(?P<line>--|\.\.|==)"
    rf"(?P<rightcard>[|o}}{{]+)\s+(?P<right>{_ENTITY})\s*:\s*(?P<label>.+)$"
)
_ALIAS = re.compile(
    r'^(?P<id>[\w.-]+)(?:\[(?:"(?P<quoted>[^"]+)"|(?P<label>[^]]+))\])?$'
)


def render_er(source: str):
    lines = source.splitlines()
    if not lines or lines[0].strip().lower() != "erdiagram":
        return None
    entities: dict[str, tuple[str, list[str]]] = {}
    relations: list[Relation] = []
    warnings: list[str] = []
    index = 1
    while index < len(lines):
        line = lines[index].strip()
        index += 1
        if not line or line.startswith("%%"):
            continue
        if line.endswith("{"):
            parsed = _entity_token(line[:-1].strip())
            if not parsed:
                warnings.append(f'dropped, unreadable entity: "{line}"')
                continue
            identifier, label = parsed
            attributes: list[str] = []
            while index < len(lines) and lines[index].strip() != "}":
                attribute = _attribute(lines[index].strip())
                if attribute and len(attributes) < 8:
                    attributes.append(attribute)
                index += 1
            index += index < len(lines)
            entities[identifier] = (label, attributes)
            continue
        relation = _RELATION.match(line)
        if relation:
            left_token = _entity_token(relation.group("left"))
            right_token = _entity_token(relation.group("right"))
            if left_token is None or right_token is None:
                warnings.append(f'dropped, unreadable relation: "{line}"')
                continue
            left, right = left_token[0], right_token[0]
            entities.setdefault(left, (left_token[1], []))
            entities.setdefault(right, (right_token[1], []))
            label = " · ".join(
                (
                    _cardinality(relation.group("leftcard")),
                    clean_text(relation.group("label")),
                    _cardinality(relation.group("rightcard")),
                )
            )
            relations.append(
                Relation(left, right, label, relation.group("line") == "..")
            )
            continue
        parsed = _entity_token(line)
        if parsed:
            entities.setdefault(parsed[0], (parsed[1], []))
        else:
            warnings.append(f'dropped, unreadable statement: "{line}"')
    blocks = {
        identifier: box_lines(label, [attributes])
        for identifier, (label, attributes) in entities.items()
    }
    return ranked_blocks(blocks, relations, warnings=warnings) if blocks else None


def _entity_token(token: str) -> tuple[str, str] | None:
    match = _ALIAS.match(token)
    if not match:
        return None
    return match.group("id"), clean_text(
        match.group("quoted") or match.group("label") or match.group("id")
    )


def _attribute(line: str) -> str:
    parts = re.findall(r'"[^"]*"|\S+', line)
    if not parts:
        return ""
    return clean_text(" ".join(part for part in parts if not part.startswith('"')))


def _cardinality(value: str) -> str:
    optional = "o" in value
    many = "{" in value or "}" in value
    if many:
        return "0..*" if optional else "1..*"
    return "0..1" if optional else "1"
