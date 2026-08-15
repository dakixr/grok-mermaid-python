import pytest

from grok_mermaid import diagram_kind, render
from grok_mermaid.width import cell_width


@pytest.mark.parametrize(
    ("kind", "source", "needles"),
    [
        (
            "state",
            "stateDiagram-v2\n[*] --> Idle\nIdle --> Running: start\nRunning --> [*]",
            ("●", "Idle", "Running", "start"),
        ),
        (
            "class",
            "classDiagram\nclass Animal {\n+int age\n+isMammal() bool\n}\n"
            "Animal <|-- Duck",
            ("Animal", "+int age", "+isMammal() bool", "Duck"),
        ),
        (
            "er",
            "erDiagram\nCUSTOMER ||--o{ ORDER : places\nCUSTOMER {\n"
            'string name PK "full name"\nint custNumber\n}',
            ("CUSTOMER", "ORDER", "string name PK", "places", "0..*"),
        ),
        (
            "sequence",
            "sequenceDiagram\nAlice->>Bob: Hello Bob\nBob-->>Alice: Hi Alice",
            ("Alice", "Bob", "Hello Bob", "Hi Alice", "▶", "◀"),
        ),
        (
            "pie",
            'pie title Pets\n"Dogs" : 386\n"Cats" : 85\n"Rats" : 15',
            ("Pets", "Dogs", "Cats", "Rats", "%"),
        ),
        (
            "mindmap",
            "mindmap\n  root((App))\n    UI\n      Buttons\n    Backend",
            ("App", "├── UI", "Buttons", "└── Backend"),
        ),
        (
            "timeline",
            "timeline\n title Web\n section Early\n 1991 : WWW\n"
            " 2004 : Web 2.0 : Social",
            ("── Web ──", "Early", "1991 ─ WWW", "Social"),
        ),
        (
            "gitgraph",
            'gitGraph\n commit id: "c1"\n branch feature\n commit id: "c2"\n'
            " checkout main\n merge feature",
            ("c1", "c2", "feature", "main", "●"),
        ),
    ],
)
def test_supported_diagram_family(
    kind: str, source: str, needles: tuple[str, ...]
) -> None:
    assert diagram_kind(source) == kind
    art = render(source)

    assert art is not None
    output = "\n".join(art.plain)
    for needle in needles:
        assert needle in output
    _assert_art_invariants(art)


CORPUS = [
    "graph TD\n A[Start] --> B[End]",
    "flowchart LR\n A --> B --> C --> D",
    "flowchart BT\n A[first] --> B[second] --> C[third]",
    "graph TD\n A[日本語ab] --> B[x]",
    "graph TD\n A --> B\n B --> C\n C --> A",
    "graph TD\n A -.-> B",
    "graph TD\n A ==> B",
    "graph TD\n A --> A",
    "graph LR\n subgraph Workers\n A --> B\n end",
    "stateDiagram-v2\n [*] --> Idle\n Idle --> Running: start\n Running --> [*]",
    'stateDiagram-v2\n state "Waiting for input" as W\n W --> Done',
    "stateDiagram-v2\n state c <<choice>>\n A --> c\n c --> B: yes",
    "stateDiagram-v2\n direction LR\n A --> B --> C",
    "stateDiagram-v2\n A --> B\n some garbage line",
    "classDiagram\n class Animal {\n +int age\n +isMammal() bool\n }\n"
    " Animal <|-- Duck",
    "classDiagram\n IShape <|.. Circle",
    "classDiagram\n Car *-- Engine\n Pond o-- Duck",
    'classDiagram\n Student "many" --> "1" School : attends',
    "classDiagram\n A ..> B",
    "erDiagram\n CUSTOMER ||--o{ ORDER : places\n CUSTOMER {\n"
    ' string name PK "full name"\n int custNumber\n }',
    "erDiagram\n A ||..o{ B : uses",
    'erDiagram\n p[Person] ||--o{ a["Bank Account"] : owns',
    "erDiagram\n LONER",
    "sequenceDiagram\n Alice->>Bob: Hello Bob\n Bob-->>Alice: Hi Alice",
    "sequenceDiagram\n participant C as Client\n participant S as Server\n"
    " C->>S: GET /",
    "sequenceDiagram\n A->>A: think",
    "sequenceDiagram\n A-x B: lost",
    "sequenceDiagram\n autonumber\n A->>B: one\n B->>A: two",
    "sequenceDiagram\n A->>B: hi\n loop retry x3\n A->>B: again\n end",
    'pie showData\n "A" : 3\n "B" : 1',
    "mindmap\n root\n  a\n  b",
    "timeline\n title T\n 2026 : shipped",
    'gitGraph\n commit id: "a"\n branch dev\n commit id: "b"',
]


@pytest.mark.parametrize("source", CORPUS)
def test_upstream_compatibility_corpus_is_safe(source: str) -> None:
    art = render(source)

    assert art is not None
    _assert_art_invariants(art)


def test_er_alias_does_not_become_character_attributes() -> None:
    art = render('erDiagram\n p[Person] ||--o{ a["Bank Account"] : owns')

    assert art is not None
    output = "\n".join(art.plain)
    assert "Person" in output
    assert "Bank Account" in output
    assert "│ B │" not in output


def test_reverse_sequence_message_uses_declared_participants_only() -> None:
    art = render("sequenceDiagram\n Alice->>Bob: hello\n Bob-->>Alice: reply")

    assert art is not None
    output = "\n".join(art.plain)
    assert output.count("Bob") == 2
    assert "Bob-" not in output
    assert "┌───│" not in output


def test_state_chain_is_center_aligned() -> None:
    art = render("stateDiagram-v2\n [*] --> Idle\n Idle --> Running\n Running --> [*]")

    assert art is not None
    assert "┌───" not in "\n".join(art.plain)


def _assert_art_invariants(art) -> None:
    assert art.width == max((cell_width(line) for line in art.plain), default=0)
    assert len(art.styled) == len(art.plain)
    for plain, spans in zip(art.plain, art.styled, strict=True):
        assert "".join(span.text for span in spans) == plain
