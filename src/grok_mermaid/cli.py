"""Command-line interface for terminal Mermaid rendering."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from importlib.metadata import version
from pathlib import Path

from .ansi import to_ansi
from .compat import compat_source_box
from .render import render


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="grok-mermaid",
        description="Render Mermaid source as Unicode terminal art.",
    )
    parser.add_argument(
        "path", nargs="?", default="-", help="source file, or - for stdin"
    )
    parser.add_argument(
        "--width",
        type=int,
        help="fall back to a wrapped source box when art exceeds this width",
    )
    parser.add_argument(
        "--color",
        choices=("auto", "always", "never"),
        default="auto",
        help="ANSI color policy (default: auto)",
    )
    parser.add_argument(
        "--version", action="version", version=version("grok-mermaid-python")
    )
    return parser


def _read_source(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Run the renderer and return a process exit status."""

    args = _parser().parse_args(argv)
    if args.width is not None and args.width < 1:
        _parser().error("--width must be at least 1")
    try:
        source = _read_source(args.path)
    except OSError as error:
        print(f"grok-mermaid: {error}", file=sys.stderr)
        return 2

    width = args.width
    if width is None and sys.stdout.isatty():
        width = shutil.get_terminal_size().columns
    art = render(source)
    if art is None or (width is not None and art.width > width):
        art = compat_source_box(source, width)

    color = args.color == "always" or (
        args.color == "auto" and sys.stdout.isatty() and "NO_COLOR" not in os.environ
    )
    rows = to_ansi(art) if color else art.plain
    if rows:
        sys.stdout.write("\n".join(rows) + "\n")
    for warning in art.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
