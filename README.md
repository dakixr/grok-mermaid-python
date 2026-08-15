# grok-mermaid-python

`grok-mermaid-python` renders Mermaid diagrams as Unicode box-drawing art for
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

Version 0.2 supports the full five-diagram surface of the original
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

Compatibility is continuously checked with golden examples, deterministic
hostile-input generation, Unicode grapheme-width cases, and public output
invariants. The 0.2 audit also exercised all 150 diagram blocks in the current
upstream golden corpus: all valid blocks in supported families rendered without
an exception; intentionally malformed blocks retained the documented `None`
fallback.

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
python -m pytest
python -m ruff check .
pyright src tests
```

## License

Apache-2.0.
