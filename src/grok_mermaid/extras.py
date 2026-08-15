"""Compact terminal renderers for non-graph Mermaid diagram families."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .art import art_from_lines, clean_text
from .width import cell_width


def render_pie(source: str):
    lines = [line.strip() for line in source.splitlines() if line.strip()]
    if not lines or not lines[0].lower().startswith("pie"):
        return None
    header = lines[0]
    show_data = "showdata" in header.lower()
    title_match = re.search(r"\btitle\s+(.+)$", header, re.I)
    title = clean_text(title_match.group(1)) if title_match else ""
    values: list[tuple[str, float]] = []
    for line in lines[1:]:
        if line.lower().startswith("title "):
            title = clean_text(line[6:])
            continue
        match = re.match(r'^"?(?P<label>.+?)"?\s*:\s*(?P<value>-?[\d.]+)$', line)
        if match:
            value = max(0.0, float(match.group("value")))
            values.append((clean_text(match.group("label")), value))
    if not values:
        return None
    total = sum(value for _, value in values) or 1
    label_width = max(cell_width(label) for label, _ in values)
    output = [title.center(label_width + 29), ""] if title else []
    for label, value in values:
        fraction = value / total
        filled = round(fraction * 20)
        percentage = round(fraction * 100)
        suffix = f"  ({value:g})" if show_data else ""
        output.append(
            f"{label}{' ' * (label_width - cell_width(label))}  "
            f"{'█' * filled}{'░' * (20 - filled)} {percentage:3d}%{suffix}"
        )
    return art_from_lines(output)


@dataclass(slots=True)
class TreeNode:
    label: str
    children: list[TreeNode] = field(default_factory=list)


def render_mindmap(source: str):
    raw = source.splitlines()
    if not raw or raw[0].strip().lower() != "mindmap":
        return None
    stack: list[tuple[int, TreeNode]] = []
    root: TreeNode | None = None
    for line in raw[1:]:
        if not line.strip() or line.lstrip().startswith("%%"):
            continue
        indent = len(line) - len(line.lstrip())
        label = clean_text(
            re.sub(r"^[\w.-]+(?:\(\(|\[|\()|(?:\)\)|\]|\))$", "", line.strip())
        )
        node = TreeNode(label)
        while stack and stack[-1][0] >= indent:
            stack.pop()
        if stack:
            stack[-1][1].children.append(node)
        elif root is None:
            root = node
        else:
            root.children.append(node)
        stack.append((indent, node))
    if root is None:
        return None
    output = [root.label]
    _tree_lines(root.children, "", output)
    return art_from_lines(output)


def _tree_lines(children: list[TreeNode], prefix: str, output: list[str]) -> None:
    for index, child in enumerate(children):
        last = index == len(children) - 1
        output.append(prefix + ("└── " if last else "├── ") + child.label)
        _tree_lines(child.children, prefix + ("    " if last else "│   "), output)


def render_timeline(source: str):
    lines = [line.strip() for line in source.splitlines()]
    if not lines or lines[0].lower() != "timeline":
        return None
    output: list[str] = []
    title = ""
    for line in lines[1:]:
        if not line or line.startswith("%%"):
            continue
        if line.lower().startswith("title "):
            title = clean_text(line[6:])
        elif line.lower().startswith("section "):
            output.append(clean_text(line[8:]))
        elif ":" in line:
            period, *events = [clean_text(part) for part in line.split(":")]
            output.extend(
                f"{period if index == 0 else ' ' * cell_width(period)} ─ {event}"
                for index, event in enumerate(events)
            )
    if title:
        output.insert(0, f"── {title} ──")
    return art_from_lines(output) if output else None


def render_gitgraph(source: str):
    lines = [line.strip() for line in source.splitlines()]
    if not lines or lines[0].lower() != "gitgraph":
        return None
    current = "main"
    branches = [current]
    commits: list[tuple[str, str]] = []
    for line in lines[1:]:
        lowered = line.lower()
        if lowered.startswith("branch "):
            current = clean_text(line.split(maxsplit=1)[1])
            if current not in branches:
                branches.append(current)
        elif lowered.startswith(("checkout ", "switch ")):
            current = clean_text(line.split(maxsplit=1)[1])
            if current not in branches:
                branches.append(current)
        elif lowered.startswith("commit"):
            match = re.search(r'\bid\s*:\s*"?([^"\s]+)', line, re.I)
            commits.append((current, match.group(1) if match else "commit"))
        elif lowered.startswith("merge "):
            branch = clean_text(line.split()[1])
            commits.append((current, f"⇐ {branch}"))
    if not commits:
        return None
    output: list[str] = []
    for branch, label in reversed(commits):
        lane = branches.index(branch)
        prefix = "│ " * lane + "● " + "│ " * (len(branches) - lane - 1)
        output.append(f"{prefix}{label} ({branch})".rstrip())
    return art_from_lines(output)
