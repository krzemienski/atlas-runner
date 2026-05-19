"""TUI — live dashboard for stream-json events.

Backed by the ``rich`` library. v0.1 ships the standalone
``scripts/claude_viz.py`` invoked from ``bin/atlas-runner``. v1.0 wraps it
in a Python module so the Python API can show the same TUI without shelling
out.

See:
    - scripts/claude_viz.py — the v0.1 production implementation
    - docs/tui-spec.md — panel layout + behavior reference
"""

from atlas_runner.tui.viz import render

__all__ = ["render"]
