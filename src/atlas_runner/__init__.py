"""Atlas Runner — universal headless runtime for any Claude prompt, chain, or plan.

v0.1.0 ships the bash CLI as the production runtime (see ``bin/atlas-runner``).
The Python package shape defined here is the v1.0 contract — implementation
lands in v1.0 per the PRD milestone table.

Quick start (Python API target shape, v1.0):

    >>> from atlas_runner import run
    >>> result = run("path/to/prompt.md")
    >>> result.session_id
    '...'

For lower-level control, use :class:`Runner`, :class:`Chain`, :class:`Step`,
and :class:`Gate` directly.

See:
    - bin/atlas-runner — the v0.1 bash CLI (current production surface)
    - docs/python-api.md — full Python API reference
    - docs/chain-spec.md — YAML chain spec dialect
    - docs/adapter-interface.md — how to write a new adapter
"""

from atlas_runner._version import __version__
from atlas_runner.core.chain import Chain, Gate, Step
from atlas_runner.core.runner import RunResult, Runner

__all__ = [
    "Chain",
    "Gate",
    "RunResult",
    "Runner",
    "Step",
    "__version__",
    "run",
]


def run(prompt_or_chain, **kwargs):
    """Top-level convenience entry point.

    Accepts a path (file), a :class:`Chain` instance, or a dict matching the
    YAML chain-spec dialect. Dispatches to :class:`Runner` for single prompts
    and to :class:`Chain.run` for chains.

    Args:
        prompt_or_chain: Path to a prompt file, a :class:`Chain` instance, or
            a dict that conforms to the chain-spec schema.
        **kwargs: Forwarded to :class:`Runner` (model, max_turns, permission_mode,
            log_dir, run_id, etc.).

    Returns:
        :class:`RunResult` for single prompts. List of :class:`RunResult` for
        chains.

    Raises:
        NotImplementedError: The Python API ships in v1.0. Use ``bin/atlas-runner``
            (bash CLI) or invoke the v0.1 driver directly.

    See:
        - docs/python-api.md
        - PRD §11 (Python API surface)
    """
    raise NotImplementedError(
        "Python API ships in v1.0 per the PRD milestone table. "
        "v0.1 production surface is the bash CLI at bin/atlas-runner. "
        "See docs/python-api.md for the v1.0 contract."
    )
