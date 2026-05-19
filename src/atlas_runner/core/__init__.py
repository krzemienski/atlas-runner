"""Core runtime: Runner, Chain, Step, Gate.

The format-agnostic execution engine. Adapters in ``atlas_runner.adapters``
translate convention-specific inputs into the core types defined here.

See docs/ARCHITECTURE.md for the component dataflow.
"""

from atlas_runner.core.chain import Chain, Gate, Step
from atlas_runner.core.runner import RunResult, Runner

__all__ = ["Chain", "Gate", "RunResult", "Runner", "Step"]
