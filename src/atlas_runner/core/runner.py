"""Runner — single-prompt headless invocation.

The Python wrapper around ``claude -p`` with 8-layer log fan-out, session-id
capture, and live TUI integration. v0.1 delegates to the bash CLI at
``bin/atlas-runner`` via subprocess. v1.0 reimplements the dispatch logic
natively in Python while keeping the bash CLI as a parallel surface.

See:
    - bin/atlas-runner — the v0.1 production driver
    - docs/python-api.md — the v1.0 Python contract
    - docs/ARCHITECTURE.md §"Runner" — design rationale
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class RunResult:
    """The result of a single :class:`Runner` invocation.

    Attributes:
        run_id: The run-id slug (also the log-file prefix under ``log_dir``).
        session_id: Claude session id captured from the ``system.init`` event.
            Empty string if the run failed before init.
        exit_code: Bash exit code from ``claude -p``. 0 = success.
        log_dir: Directory containing the 8 log layers + session + summary.
        summary: Parsed contents of ``<run_id>.summary.json`` if available.
        raw_path: Absolute path to ``<run_id>.raw.log``.
        jsonl_path: Absolute path to ``<run_id>.jsonl``.
        events_path: Absolute path to ``<run_id>.events.jsonl``.
        tools_path: Absolute path to ``<run_id>.tools.csv``.
        agents_path: Absolute path to ``<run_id>.agents.jsonl``.
        tokens_path: Absolute path to ``<run_id>.tokens.csv``.
        errors_path: Absolute path to ``<run_id>.errors.log``.
        session_path: Absolute path to ``<run_id>.session``.
    """

    run_id: str
    session_id: str
    exit_code: int
    log_dir: Path
    summary: dict[str, Any] = field(default_factory=dict)
    raw_path: Path | None = None
    jsonl_path: Path | None = None
    events_path: Path | None = None
    tools_path: Path | None = None
    agents_path: Path | None = None
    tokens_path: Path | None = None
    errors_path: Path | None = None
    session_path: Path | None = None

    @property
    def succeeded(self) -> bool:
        """True iff exit_code == 0 AND session_id was captured."""
        return self.exit_code == 0 and bool(self.session_id)


@dataclass
class Runner:
    """Single-prompt headless runner.

    Configures and invokes ``claude -p`` with sane defaults. v0.1 shells out
    to ``bin/atlas-runner``; v1.0 implements the dispatch natively.

    Attributes:
        model: Claude model id (default: ``claude-opus-4-7``).
        max_turns: Cap on agent turns (default: 250).
        permission_mode: One of ``acceptEdits``, ``bypassPermissions``,
            ``default``, ``plan`` (default: ``acceptEdits``).
        log_dir: Where the 8 log layers land (default: ``./logs/``).
        run_id: Override the auto-generated run-id slug.
        tui: Show the live TUI (default: True; False = headless background run).
        extra_dirs: Additional ``--add-dir`` paths passed to ``claude``.
    """

    model: str = "claude-opus-4-7"
    max_turns: int = 250
    permission_mode: str = "acceptEdits"
    log_dir: Path = field(default_factory=lambda: Path("./logs"))
    run_id: str | None = None
    tui: bool = True
    extra_dirs: list[Path] = field(default_factory=list)

    def run(self, prompt_file: Path | str) -> RunResult:
        """Execute one prompt file headlessly and return a :class:`RunResult`.

        Args:
            prompt_file: Path to a markdown / plain text / YAML-frontmatter file.

        Returns:
            :class:`RunResult` with paths to every log layer + session id.

        Raises:
            NotImplementedError: v0.1 ships the bash CLI as production surface.
                v1.0 implements this method natively.
        """
        raise NotImplementedError(
            "Runner.run() ships in v1.0. v0.1 production surface is bin/atlas-runner. "
            "See docs/python-api.md for the v1.0 contract."
        )

    def resume(self, session_id: str) -> RunResult:
        """Resume a previously-interrupted session by session id.

        Args:
            session_id: The Claude session id captured in a prior run's
                ``<run_id>.session`` file.

        Returns:
            :class:`RunResult` for the resumed run.

        Raises:
            NotImplementedError: v0.1 production surface is bin/atlas-runner.
        """
        raise NotImplementedError(
            "Runner.resume() ships in v1.0. v0.1: RESUME_ID=<id> bin/atlas-runner."
        )
