"""Chain spec adapter — the canonical YAML format.

Loads a declarative YAML chain spec and produces a :class:`Chain` with N
:class:`Step` objects + inter-step :class:`Gate` conditions.

See docs/chain-spec.md for the full YAML dialect. Example specs live under
examples/chain-spec/.
"""

from __future__ import annotations

from pathlib import Path

from atlas_runner.core.chain import Chain

name = "chain-spec"
description = "Declarative YAML chain spec (Atlas Runner native dialect)."


def detect(input_path: Path | str) -> bool:
    """Detect: is this a .yaml / .yml file with a top-level ``steps:`` key?"""
    p = Path(input_path)
    if not p.is_file():
        return False
    if p.suffix not in {".yaml", ".yml"}:
        return False
    # Cheap check: look for "steps:" in the first ~200 chars
    try:
        head = p.read_text(encoding="utf-8")[:200]
        return "steps:" in head
    except OSError:
        return False


def to_chain(input_path: Path | str) -> Chain:
    """Parse the YAML and construct a :class:`Chain`.

    Raises:
        NotImplementedError: ships in v1.0.
    """
    raise NotImplementedError(
        "chain_spec.to_chain() ships in v1.0. See docs/chain-spec.md for the dialect."
    )
