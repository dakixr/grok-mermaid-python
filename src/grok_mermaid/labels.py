"""Label normalization and wrapping ported from grok-mermaid v0.2.2."""

from __future__ import annotations

import re
import unicodedata

from .width import cell_width, measured

WRAP_WIDTH = 24
MAX_LINES = 4
MAX_LABEL = 28
LABEL_BREAK_CHARS = ("_", "-", ".", "/")

_CONTROLS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_HTML_FORMAT_TAGS = {
    "b",
    "strong",
    "i",
    "em",
    "u",
    "s",
    "strike",
    "del",
    "ins",
    "mark",
    "small",
    "big",
    "sub",
    "sup",
    "code",
    "kbd",
    "samp",
    "var",
    "tt",
    "span",
    "font",
    "q",
    "abbr",
    "cite",
    "pre",
}
_NAMED_ENTITIES = {"lt": "<", "gt": ">", "amp": "&", "quot": '"', "apos": "'"}


def ascii_lower(text: str) -> str:
    return re.sub(r"[A-Z]", lambda match: match.group().lower(), text)


def ascii_upper(text: str) -> str:
    return re.sub(r"[a-z]", lambda match: match.group().upper(), text)


def strip_controls(source: str) -> str:
    return _CONTROLS.sub("", source)


def src_lines(source: str) -> list[str]:
    lines = [line[:-1] if line.endswith("\r") else line for line in source.split("\n")]
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def is_alphanumeric(character: str) -> bool:
    return bool(character) and (
        character.isalpha()
        or character.isnumeric()
        or unicodedata.category(character).startswith("L")
    )


def is_id_char(character: str) -> bool:
    return is_alphanumeric(character) or character == "_"


def decode_html_entities(text: str) -> str:
    if "&" not in text:
        return text
    output: list[str] = []
    index = 0
    while index < len(text):
        if text[index] != "&":
            output.append(text[index])
            index += 1
            continue
        semicolon = text.find(";", index + 1, min(index + 12, len(text)))
        decoded = (
            _decode_entity(text[index + 1 : semicolon]) if semicolon >= 0 else None
        )
        if decoded is None:
            output.append("&")
            index += 1
        else:
            output.append(decoded)
            index = semicolon + 1
    return "".join(output)


def _decode_entity(body: str) -> str | None:
    if body in _NAMED_ENTITIES:
        return _NAMED_ENTITIES[body]
    if not body.startswith("#"):
        return None
    number = body[1:]
    base = 16 if number[:1].lower() == "x" else 10
    digits = number[1:] if base == 16 else number
    if not digits or not re.fullmatch(
        r"[0-9a-fA-F]+" if base == 16 else r"[0-9]+", digits
    ):
        return None
    code = int(digits, base)
    if (
        code > 0x10FFFF
        or 0xD800 <= code <= 0xDFFF
        or code < 0x20
        or 0x7F <= code <= 0x9F
    ):
        return None
    return chr(code)


def strip_markdown(text: str) -> str:
    characters = list(text.replace("`", "").replace("**", "").replace("__", ""))
    output: list[str] = []
    for index, character in enumerate(characters):
        in_word = (
            index > 0
            and index + 1 < len(characters)
            and is_alphanumeric(characters[index - 1])
            and is_alphanumeric(characters[index + 1])
        )
        if character in {"*", "_"} and not in_word:
            continue
        output.append(character)
    return "".join(output).strip()


def strip_html_tags(text: str) -> str:
    output: list[str] = []
    index = 0
    while index < len(text):
        if text[index] == "<":
            tag = _html_tag_at(text, index)
            if tag:
                name, end = tag
                lowered = name.lower()
                if lowered == "br":
                    output.append(" ")
                    index = end
                    continue
                if lowered in _HTML_FORMAT_TAGS:
                    index = end
                    continue
        output.append(text[index])
        index += 1
    return "".join(output)


def _html_tag_at(text: str, start: int) -> tuple[str, int] | None:
    index = start + 1
    if index < len(text) and text[index] == "/":
        index += 1
    name_start = index
    while index < len(text) and text[index].isascii() and text[index].isalnum():
        index += 1
    if index == name_start:
        return None
    name = text[name_start:index]
    while index < len(text) and text[index] != ">":
        if text[index] == "<":
            return None
        index += 1
    return (name, index + 1) if index < len(text) else None


def clean_label(raw: str) -> str:
    trimmed = strip_html_tags(raw.strip()).strip()
    if len(trimmed) >= 2 and trimmed[0] == trimmed[-1] and trimmed[0] in {'"', "'"}:
        unquoted = trimmed[1:-1].strip()
    else:
        unquoted = trimmed
    if len(unquoted) >= 2 and unquoted.startswith("`") and unquoted.endswith("`"):
        unquoted = strip_markdown(unquoted[1:-1].strip())
    return decode_html_entities(unquoted)


def wrap_label(label: str, width: int, max_lines: int) -> list[str]:
    width = max(1, width)
    lines: list[str] = []
    current = ""
    current_width = 0
    for word in filter(None, re.split(r"\s+", label)):
        word_width = cell_width(word)
        if word_width > width:
            if current:
                lines.append(current)
                current = ""
            chunk = ""
            chunk_width = 0
            for cluster, cluster_width_value in measured(word):
                if chunk_width + cluster_width_value > width and chunk:
                    point = max(
                        (chunk.rfind(char) for char in LABEL_BREAK_CHARS), default=-1
                    )
                    carry = "" if point < 0 else chunk[point + 1 :]
                    lines.append(chunk if point < 0 else chunk[: point + 1])
                    chunk = carry
                    chunk_width = cell_width(carry)
                chunk += cluster
                chunk_width += cluster_width_value
            current, current_width = chunk, chunk_width
        elif not current:
            current, current_width = word, word_width
        elif current_width + 1 + word_width <= width:
            current += f" {word}"
            current_width += 1 + word_width
        else:
            lines.append(current)
            current, current_width = word, word_width
    if current:
        lines.append(current)
    if not lines:
        lines.append("")
    if len(lines) > max_lines:
        del lines[max_lines:]
        target = max(1, width - 1)
        fitted = ""
        used = 0
        for cluster, cluster_width_value in measured(lines[-1]):
            if used + cluster_width_value > target:
                break
            fitted += cluster
            used += cluster_width_value
        lines[-1] = f"{fitted}…"
    return lines


def fit_label(label: str, inner: int) -> str:
    if cell_width(label) <= inner:
        return label
    output = ""
    used = 0
    for cluster, cluster_width_value in measured(label):
        if used + cluster_width_value + 1 > inner:
            break
        output += cluster
        used += cluster_width_value
    return f"{output}…"
