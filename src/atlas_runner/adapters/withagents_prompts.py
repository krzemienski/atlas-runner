"""WithAgents prompts adapter — the ``.prompts/{N}-{topic}-{purpose}/`` convention.

Adapts the prompt-numbering convention used by the
``anthropic-skills:create-meta-prompts`` skill in the WithAgents ecosystem.
Each ``.prompts/00N-*/00N-*.md`` becomes one :class:`Step`. Sequential
numbering implies sequential ordering.

See docs/adapter-interface.md §"withagents-prompts adapter".
"""

from __future__ import annotations

from pathlib import Path

from atlas_runner.core.chain import Chain

name = "withagents-prompts"
description = "The .prompts/{N}-{topic}-{purpose}/ convention from create-meta-prompts."


def detect(input_path: Path | str) -> bool:
    """Detect: is this a ``.prompts/`` directory or a single ``00N-*/`` dir?"""
    p = Path(input_path)
    if not p.is_dir():
        return False
    # Either it's `.prompts/` (contains numbered subdirs) or it's a single
    # numbered subdir (e.g., `.prompts/005-foo-do/`).
    name = p.name
    if name == ".prompts":
        return True
    if len(name) >= 4 and name[:3].isdigit() and name[3] == "-":
        return True
    return False


def to_chain(input_path: Path | str) -> Chain:
    """Walk the ``.prompts/`` tree and produce one :class:`Step` per prompt dir.

    Raises:
        NotImplementedError: ships in v1.0.
    """
    raise NotImplementedError(
        "withagents_prompts.to_chain() ships in v1.0. "
        "See docs/adapter-interface.md."
    )
