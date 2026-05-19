"""Chain — declarative multi-step orchestration.

A :class:`Chain` is an ordered list of :class:`Step` objects with optional
:class:`Gate` conditions between steps. Each step is a single Atlas Runner
invocation; gates decide whether the next step proceeds.

Chain specs can be loaded from YAML via :meth:`Chain.from_yaml` or constructed
imperatively in Python. The YAML dialect is documented in docs/chain-spec.md.

See:
    - docs/chain-spec.md — YAML chain-spec dialect reference
    - docs/python-api.md §"Chain" — Python construction patterns
    - examples/chain-spec/ — runnable chain-spec examples
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

GateType = Literal[
    "file_exists",
    "file_does_not_match",
    "exit_code_zero",
    "summary_field_equals",
]


@dataclass
class Gate:
    """A predicate that gates progression to the next step.

    Attributes:
        type: One of the supported gate types (see :data:`GateType`).
        path: For ``file_exists`` / ``file_does_not_match``: the path to check.
        pattern: For ``file_does_not_match``: regex that MUST NOT match.
        field_name: For ``summary_field_equals``: the SUMMARY.json field name.
        expected: For ``summary_field_equals``: the expected value.

    Examples:
        Gate the next step on a SUMMARY.md not containing "FAIL"::

            Gate(type="file_does_not_match", path=".prompts/.../SUMMARY.md",
                 pattern=r"FAIL")

        Gate on a JSON summary field value::

            Gate(type="summary_field_equals", field_name="status",
                 expected="PASS")
    """

    type: GateType
    path: Path | None = None
    pattern: str | None = None
    field_name: str | None = None
    expected: Any = None

    def evaluate(self, run_result: Any) -> bool:
        """Evaluate the gate against a completed run.

        Returns:
            True if the gate passes (next step proceeds). False halts the chain.

        Raises:
            NotImplementedError: v0.1 production surface is bin/atlas-runner.
                v1.0 implements gate evaluation natively.
        """
        raise NotImplementedError(
            "Gate.evaluate() ships in v1.0. See docs/chain-spec.md §'Gates'."
        )


@dataclass
class Step:
    """One step in a :class:`Chain` — a single prompt invocation.

    Attributes:
        name: Step identifier (used in log paths and gate references).
        prompt_file: Path to the prompt file for this step.
        adapter: Optional adapter override (default: format-detect from path).
        max_turns: Step-specific max turns (overrides chain default).
        gate: Optional :class:`Gate` evaluated after this step completes.
            If the gate fails, the chain halts.
    """

    name: str
    prompt_file: Path
    adapter: str | None = None
    max_turns: int | None = None
    gate: Gate | None = None


@dataclass
class Chain:
    """An ordered sequence of :class:`Step` objects.

    Attributes:
        steps: The ordered list of steps. Executed sequentially in v1.0.
            Parallel-step DAG execution lands in v2.0 per the PRD milestone.
        default_max_turns: Fallback max-turns when a step doesn't override.
        chain_id: Optional identifier for the chain (default: auto-generated).

    Examples:
        Build a chain imperatively::

            chain = Chain(steps=[
                Step(name="research", prompt_file="prompts/research.md"),
                Step(name="plan", prompt_file="prompts/plan.md",
                     gate=Gate(type="exit_code_zero")),
                Step(name="execute", prompt_file="prompts/execute.md"),
            ])
            chain.run()

        Load a chain from YAML::

            chain = Chain.from_yaml("chain.yaml")
            chain.run()
    """

    steps: list[Step] = field(default_factory=list)
    default_max_turns: int = 250
    chain_id: str | None = None

    @classmethod
    def from_yaml(cls, path: Path | str) -> Chain:
        """Load a chain spec from a YAML file.

        See docs/chain-spec.md for the YAML dialect.

        Raises:
            NotImplementedError: ships in v1.0.
        """
        raise NotImplementedError(
            "Chain.from_yaml() ships in v1.0. See docs/chain-spec.md."
        )

    @classmethod
    def from_anneal(cls, plan_dir: Path | str) -> Chain:
        """Load a chain from an Anneal plan output directory.

        Anneal plans are structured: phase-00, phase-01, ..., phase-NN. Each
        phase becomes one :class:`Step`. Phase verdicts become gates.

        See:
            - docs/adapter-interface.md §"anneal adapter"
            - PRD §14 (Anneal integration shape — first-class flag)

        Raises:
            NotImplementedError: ships in v1.0.
        """
        raise NotImplementedError(
            "Chain.from_anneal() ships in v1.0. See docs/adapter-interface.md §anneal."
        )

    def run(self) -> list[Any]:
        """Execute the chain sequentially.

        Returns:
            A list of :class:`RunResult` (one per step). The list is truncated
            at the failing step if a gate fails.

        Raises:
            NotImplementedError: ships in v1.0. v0.1 uses bash chain runners
                like examples/chain-runner/brand-voice-v1.2-chain.sh.
        """
        raise NotImplementedError(
            "Chain.run() ships in v1.0. v0.1 uses bash chain runners. "
            "See examples/chain-runner/brand-voice-v1.2-chain.sh."
        )
