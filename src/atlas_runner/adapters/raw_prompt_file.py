"""Raw prompt file adapter.

The simplest adapter: takes any file path and treats it as a single-prompt
chain (one :class:`Step`). Handles markdown, plain text, and files with YAML
frontmatter (the frontmatter is passed through verbatim — Claude can parse it).

Detection: anything that's a readable file and isn't recognized by a more
specific adapter (chain_spec YAML, anneal plan dir, etc.).
"""

from __future__ import annotations

from pathlib import Path

from atlas_runner.adapters.base import AdapterError
from atlas_runner.core.chain import Chain, Step

name = "raw-prompt-file"
description = "Any prompt file at any path (markdown, plain text, YAML frontmatter)."


def detect(input_path: Path | str) -> bool:
    """Detect: is this a single readable file (not a directory, not YAML chain)?"""
    p = Path(input_path)
    return p.is_file() and p.suffix not in {".yaml", ".yml"}


def to_chain(input_path: Path | str) -> Chain:
    """Wrap the file in a one-step :class:`Chain`.

    Raises:
        NotImplementedError: ships in v1.0.
    """
    raise NotImplementedError(
        "raw_prompt_file.to_chain() ships in v1.0. "
        "v0.1: PROMPT_FILE=<path> bin/atlas-runner"
    )
