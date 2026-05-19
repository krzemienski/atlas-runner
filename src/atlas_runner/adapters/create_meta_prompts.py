"""create-meta-prompts adapter — direct ingestion of the skill's output.

The ``anthropic-skills:create-meta-prompts`` skill produces a folder structure
with a top-level prompt file and a ``completed/`` subfolder. This adapter
reads the skill output directly without requiring the user to manually wire
up a chain spec.

See docs/adapter-interface.md §"create-meta-prompts adapter".
"""

from __future__ import annotations

from pathlib import Path

from atlas_runner.core.chain import Chain

name = "create-meta-prompts"
description = "Output of the anthropic-skills:create-meta-prompts skill."


def detect(input_path: Path | str) -> bool:
    """Detect: is this a single create-meta-prompts output directory?

    Indicators: a ``.md`` file with the same name as the directory, plus a
    ``completed/`` subfolder.
    """
    p = Path(input_path)
    if not p.is_dir():
        return False
    expected_prompt = p / f"{p.name}.md"
    has_completed = (p / "completed").is_dir()
    return expected_prompt.is_file() and has_completed


def to_chain(input_path: Path | str) -> Chain:
    """Read the prompt file + SUMMARY.md and produce a one-step :class:`Chain`.

    Raises:
        NotImplementedError: ships in v1.0.
    """
    raise NotImplementedError(
        "create_meta_prompts.to_chain() ships in v1.0."
    )
