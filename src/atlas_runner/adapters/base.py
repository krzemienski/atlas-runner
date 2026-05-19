"""Adapter protocol — the contract every adapter implements.

An adapter takes a convention-specific input (a directory, a YAML file, a
piped string) and produces a :class:`atlas_runner.Chain` (which may have one
or many :class:`Step` objects). The core runtime does not know — and does not
care — which convention produced the chain.

This separation is the central design line. Convention knowledge lives in
adapters; format-agnostic execution lives in core. Adding a new convention =
adding a new adapter, never modifying core.

See docs/adapter-interface.md for the full contract + how to write a new
adapter.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from atlas_runner.core.chain import Chain


class AdapterError(Exception):
    """Raised when an adapter cannot process its input.

    Adapter implementations should raise this with a clear message rather
    than returning malformed :class:`Chain` objects.
    """


@runtime_checkable
class Adapter(Protocol):
    """Protocol every adapter implements.

    Attributes:
        name: Adapter identifier used in CLI ``--adapter <name>`` and in
            chain-spec ``adapter:`` overrides.
        description: Short one-line description for ``atlas-runner --list-adapters``.
    """

    name: str
    description: str

    def detect(self, input_path: Path | str) -> bool:
        """Return True if this adapter recognizes the given input.

        Used for ``--format auto`` detection. Should be cheap (filesystem
        checks only, no parsing).

        Args:
            input_path: A path the user passed to atlas-runner.

        Returns:
            True if this adapter can process the input.
        """
        ...

    def to_chain(self, input_path: Path | str) -> Chain:
        """Convert the input into a :class:`Chain`.

        Args:
            input_path: A path or input that :meth:`detect` returned True for.

        Returns:
            A :class:`Chain` ready for execution.

        Raises:
            :class:`AdapterError`: if the input cannot be processed.
        """
        ...
