"""Exact grok-mermaid v0.2.2 compatibility backend.

The upstream Apache-2.0 JavaScript is bundled as an inert resource and runs in
an embedded V8 isolate. No Node.js installation, subprocess, or network access
is required at runtime.
"""

from __future__ import annotations

import json
import weakref
from atexit import register
from importlib.resources import files
from threading import Lock, local
from typing import Any, cast

from py_mini_racer import JSOOMException, JSTimeoutException, MiniRacer

from .model import MermaidArt, Span

_STATE = local()
_CONTEXTS: weakref.WeakSet[MiniRacer] = weakref.WeakSet()
_CONTEXTS_LOCK = Lock()


def _close_contexts() -> None:
    with _CONTEXTS_LOCK:
        contexts = list(_CONTEXTS)
    for context in contexts:
        context.close()


register(_close_contexts)


def _context() -> MiniRacer:
    context = getattr(_STATE, "context", None)
    if context is None:
        context = MiniRacer()
        bundle = files("grok_mermaid").joinpath("_vendor/grok-mermaid.js").read_text()
        context.eval(bundle)
        with _CONTEXTS_LOCK:
            _CONTEXTS.add(context)
        _STATE.context = context
    return cast(MiniRacer, context)


def _call(name: str, source: str, *args: object) -> Any:
    context = _context()
    encoded = ",".join(
        json.dumps(value, ensure_ascii=False) for value in (source, *args)
    )
    try:
        result = context.eval(
            f"JSON.stringify(GrokMermaid.{name}({encoded}))",
            timeout_sec=2.0,
            max_memory=64 * 1024 * 1024,
        )
    except (JSOOMException, JSTimeoutException):
        context.close()
        _STATE.context = None
        return None
    return None if result is None else json.loads(cast(str, result))


def compat_kind(source: str) -> str | None:
    return cast(str | None, _call("diagramKind", source))


def compat_render(source: str) -> MermaidArt | None:
    raw = _call("render", source)
    if raw is None:
        return None
    return MermaidArt(
        plain=raw["plain"],
        styled=[
            [Span(text=span["text"], cls=span["cls"]) for span in row]
            for row in raw["styled"]
        ],
        width=raw["width"],
        warnings=raw["warnings"],
    )


def compat_source_box(source: str, max_width: int | None = None) -> MermaidArt:
    raw = _call("sourceBox", source, *(() if max_width is None else (max_width,)))
    return MermaidArt(
        plain=raw["plain"],
        styled=[
            [Span(text=span["text"], cls=span["cls"]) for span in row]
            for row in raw["styled"]
        ],
        width=raw["width"],
        warnings=raw["warnings"],
    )
