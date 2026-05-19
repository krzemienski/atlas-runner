"""stdin adapter — piped prompt or chain spec.

Reads from standard input. The content is sniffed: if it parses as YAML with
a top-level ``steps:`` key, treated as a chain spec; otherwise treated as a
single raw prompt.

See docs/adapter-interface.md §"stdin adapter".
"""

from __future__ import annotations

from pathlib import Path

from atlas_runner.core.chain import Chain

name = "stdin"
description = "Piped input via standard input (raw prompt or YAML chain spec)."


def detect(input_path: Path | str) -> bool:
    """Detect: is the input the literal string ``"-"`` (stdin marker)?"""
    return str(input_path) == "-"


def to_chain(input_path: Path | str) -> Chain:
    """Read stdin, sniff format, produce a :class:`Chain`.

    Raises:
        NotImplementedError: ships in v1.0. v0.1: ``cat prompt.md | PROMPT_FILE=- bin/atlas-runner``.
    """
    raise NotImplementedError(
        "stdin.to_chain() ships in v1.0. "
        "v0.1: cat prompt.md | PROMPT_FILE=- bin/atlas-runner"
    )
