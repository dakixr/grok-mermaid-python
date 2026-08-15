# grok-mermaid-python

`grok-mermaid-python` renders Mermaid diagrams as Unicode box-drawing art for
terminals through a typed Python API. For the original five diagram families it
embeds the Apache-2.0 `grok-mermaid` v0.2.2 engine in an in-process V8 isolate;
it does **not** require Node.js, a browser, subprocesses, or network access.
Four additional families use native Python renderers.

```python
from grok_mermaid import render

art = render("""\
flowchart LR
  start[Start] --> done[Done]
""")

if art:
    print("\n".join(art.plain))
```

```text
┌───────┐    ┌──────┐
│ Start ├───▶│ Done │
└───────┘    └──────┘
```

It also installs a CLI. It reads stdin by default, accepts a file path, and
uses the source-box fallback for unsupported or over-wide diagrams:

```sh
printf 'flowchart LR\nA[Start] --> B[Done]\n' | grok-mermaid
grok-mermaid --width 80 diagram.mmd
grok-mermaid --color always diagram.mmd
```

## Status

Version 0.3 supports the complete five-diagram surface of the original
`grok-mermaid` renderer—flowchart, state, class, ER, and sequence—and four
additional families from current `lovely-mermaid`: pie, mindmap, timeline, and
git graph. Unsupported Mermaid grammars return `None`; callers should retain
the original source block.

| Family | Original `grok-mermaid` | This port |
| --- | --- | --- |
| Flowchart | ✓ | ✓ |
| State | ✓ | ✓ |
| Class | ✓ | ✓ |
| ER | ✓ | ✓ |
| Sequence | ✓ | ✓ |
| Pie | — | ✓ |
| Mindmap | — | ✓ |
| Timeline | — | ✓ |
| Git graph | — | ✓ |

Compatibility is locked by a 141-case differential fixture captured from the
published npm package. Every one of the 129 cases v0.2.2 renders matches exactly
for plain rows, semantic spans, display width, and warnings. The port renders
nine additional cases that v0.2.2 recognizes but declines, plus pie, mindmap,
timeline, and git graph diagrams. A deterministic 900-source sweep, hostile
input tests, and Unicode grapheme cases exercise the extended renderers.

The V8 context is retained per thread, so calls do not spawn a process and
parallel callers do not share mutable engine state. The first original-family
render initializes that thread's isolate; subsequent calls reuse it.

The public API mirrors the useful core of the TypeScript project:

- `render(source) -> MermaidArt | None`
- `diagram_kind(source) -> str | None`
- `source_box(source, max_width=None) -> MermaidArt`
- `to_ansi(art, theme=None) -> list[str]`

Pythonic snake-case names and compatibility aliases (`diagramKind`,
`sourceBox`, and `toAnsi`) are exported.

`MermaidArt.width` is terminal-cell width, so renderers can choose a source
fallback before printing a diagram that would wrap.

## Development

```sh
uv run --group dev pytest -q
uv run --group dev ruff check .
uv run --group dev ruff format --check .
uv run --group dev pyright src tests
uv build
```

## License

Apache-2.0. See `NOTICE` for bundled upstream attribution.
