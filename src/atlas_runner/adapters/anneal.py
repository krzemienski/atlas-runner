"""Anneal adapter — ingest an Anneal plan output directory.

Anneal (https://github.com/krzemienski/anneal) produces structured plan
directories with files like ``phase-00-preflight.md``, ``phase-01-research.md``,
etc. Each phase becomes one :class:`Step`. Phase verdict files become
:class:`Gate` conditions.

This is the first-class integration between Atlas Runner and the Anneal
planner (per Q14 lock + DECISIONS-LOCKED.md). CLI shortcut: ::

    atlas-runner --from-anneal <plan-dir>

See docs/adapter-interface.md §"anneal adapter" for the full canonical
contract: which files are required, which are optional, and how phase
ordering is determined.
"""

from __future__ import annotations

from pathlib import Path

from atlas_runner.core.chain import Chain

name = "anneal"
description = "An Anneal plan directory (phase-NN-*.md files + optional verdicts)."


def detect(input_path: Path | str) -> bool:
    """Detect: does the dir contain at least one ``phase-NN-*.md`` file?"""
    p = Path(input_path)
    if not p.is_dir():
        return False
    for entry in p.iterdir():
        n = entry.name
        if entry.is_file() and n.startswith("phase-") and n.endswith(".md"):
            return True
    return False


def to_chain(input_path: Path | str) -> Chain:
    """Walk the plan dir, sort phases numerically, produce a :class:`Chain`.

    Raises:
        NotImplementedError: ships in v1.0.
    """
    raise NotImplementedError(
        "anneal.to_chain() ships in v1.0. See docs/adapter-interface.md §'anneal adapter'."
    )
