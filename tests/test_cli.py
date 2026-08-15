from __future__ import annotations

import subprocess
import sys


def _run(*args: str, source: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "grok_mermaid", *args],
        input=source,
        text=True,
        capture_output=True,
        check=False,
    )


def test_cli_renders_stdin_without_color_when_piped() -> None:
    result = _run(source="flowchart LR\nA[Start] --> B[Done]")
    assert result.returncode == 0
    assert "Start" in result.stdout and "Done" in result.stdout
    assert "\x1b[" not in result.stdout
    assert result.stderr == ""


def test_cli_can_force_color() -> None:
    result = _run("--color", "always", source="flowchart LR\nA --> B")
    assert result.returncode == 0
    assert "\x1b[" in result.stdout


def test_cli_uses_source_fallback_for_unsupported_and_overwide_input() -> None:
    unsupported = _run(source="gantt\n title Plan")
    narrow = _run("--width", "8", source="flowchart LR\nA[long label] --> B")
    assert "mermaid: gantt" in unsupported.stdout
    assert "mermaid: flowchart" in narrow.stdout


def test_cli_reports_missing_files_without_a_traceback() -> None:
    result = _run("/definitely/not/a/real/mermaid-file")
    assert result.returncode == 2
    assert "grok-mermaid:" in result.stderr
    assert "Traceback" not in result.stderr
