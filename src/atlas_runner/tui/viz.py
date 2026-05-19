"""TUI render entry point — Python wrapper around ``scripts/claude_viz.py``.

v0.1 shells out to the standalone viz script. v1.0 reimplements the panel
layout natively as a ``rich.Live`` application embedded in the Python
package.

See docs/tui-spec.md for the panel layout and behavior contract.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterator


def render(events: Iterator[dict], run_id: str, log_dir: Path, max_turns: int) -> None:
    """Render the live TUI for a stream of Claude events.

    Args:
        events: Iterator over parsed stream-json events from ``claude -p``.
        run_id: The run-id slug (used in panel header).
        log_dir: Where the TUI writes its own derived layers
            (events.jsonl, tools.csv, agents.jsonl, tokens.csv, errors.log,
            summary.json).
        max_turns: Cap for the turn-progress bar.

    Raises:
        NotImplementedError: v0.1 production path is ``scripts/claude_viz.py``
            invoked via subprocess from ``bin/atlas-runner``. The Python
            wrapper ships in v1.0.
    """
    raise NotImplementedError(
        "tui.render() ships in v1.0. v0.1: scripts/claude_viz.py invoked via bin/atlas-runner."
    )
