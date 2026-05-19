"""agent-sdk-composition.py — Atlas Runner inside the Claude Agent SDK.

Atlas Runner's top-level :func:`atlas_runner.run` returns typed
:class:`RunResult` objects, which makes it composable inside a Claude Agent
SDK workflow. This example shows a Claude Agent SDK tool that delegates a
sub-task to Atlas Runner and reads the result back from the structured log
fan-out.

Ships in v1.0 (both Atlas Runner's Python API and the Agent SDK integration).
Until then, the SDK can call Atlas Runner via subprocess on ``bin/atlas-runner``
and read the same artifact set from ``./logs/``.

See:
    - docs/python-api.md §"Agent SDK composition"
    - PRD §11 + AC-28 (typed result from top-level run() function)
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from atlas_runner import run


async def delegate_subtask(prompt_file: Path) -> dict:
    """Hand a prompt off to Atlas Runner, return a structured summary.

    This is the kind of helper a Claude Agent SDK tool would call to spawn
    a focused headless sub-run that produces evidence in the 8 log layers.
    """
    # Run synchronously inside an async wrapper (asyncio.to_thread keeps
    # the SDK event loop responsive while Atlas Runner blocks).
    result = await asyncio.to_thread(
        run,
        prompt_file,
        model="claude-opus-4-7",
        max_turns=120,
        tui=False,  # Headless inside an SDK workflow — no terminal to render to
    )

    return {
        "succeeded": result.succeeded,
        "session_id": result.session_id,
        "run_id": result.run_id,
        "log_dir": str(result.log_dir),
        "summary": result.summary,
    }


async def main() -> None:
    """Demo: spawn three Atlas Runner sub-runs from inside an SDK workflow."""
    prompts = [
        Path("prompts/research-tool-a.md"),
        Path("prompts/research-tool-b.md"),
        Path("prompts/research-tool-c.md"),
    ]
    # Three parallel headless runs — each gets its own session id + log layers.
    results = await asyncio.gather(*(delegate_subtask(p) for p in prompts))

    for r in results:
        status = "✓" if r["succeeded"] else "✗"
        print(f"{status} {r['run_id']} — session {r['session_id'][:8]}")


if __name__ == "__main__":
    asyncio.run(main())
