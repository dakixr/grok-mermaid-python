# grok-mermaid-python

`grok-mermaid-python` renders Mermaid flowcharts as Unicode box-drawing art for
terminals. It is a native Python implementation inspired by
[`grok-mermaid`](https://github.com/xl0/grok-mermaid), rather than a browser,
SVG, or Node wrapper.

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

## Status

Version 0.1 renders `graph` / `flowchart` diagrams with `TD`, `TB`, `BT`,
`LR`, and `RL` direction, rectangular, rounded, and decision nodes, labelled
and dotted links, and simple `subgraph` membership. Unsupported Mermaid
grammars return `None`; callers should retain the original source block.

The public API mirrors the useful core of the TypeScript project:

- `render(source) -> MermaidArt | None`
- `diagram_kind(source) -> str | None`
- `source_box(source, max_width=None) -> MermaidArt`

`MermaidArt.width` is terminal-cell width, so renderers can choose a source
fallback before printing a diagram that would wrap.

## Development

```sh
python -m pytest
python -m ruff check .
```

## License

Apache-2.0.
