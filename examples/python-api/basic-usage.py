"""basic-usage.py — minimal Atlas Runner Python API invocation.

The Python API ships in v1.0. This file shows the target shape. Until v1.0
lands, use the bash CLI (``bin/atlas-runner``) directly — see
``examples/chain-runner/brand-voice-v1.2-chain.sh`` for a real composition.

Run (target shape, v1.0):

    python examples/python-api/basic-usage.py path/to/prompt.md

See:
    - docs/python-api.md
    - PRD §11 (Python API surface)
"""

from __future__ import annotations

import sys
from pathlib import Path

from atlas_runner import Runner


def main(prompt_file: Path) -> int:
    """Run a single prompt headlessly and print the resulting session id."""
    runner = Runner(
        model="claude-opus-4-7",
        max_turns=120,
        permission_mode="acceptEdits",
        log_dir=Path("./logs"),
        tui=True,
    )
    result = runner.run(prompt_file)

    if result.succeeded:
        print(f"✓ run {result.run_id} succeeded — session {result.session_id}")
        print(f"  Logs: {result.log_dir}/{result.run_id}.*")
        return 0
    else:
        print(f"✗ run {result.run_id} failed (exit {result.exit_code})", file=sys.stderr)
        return result.exit_code


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python basic-usage.py <prompt-file>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(Path(sys.argv[1])))
