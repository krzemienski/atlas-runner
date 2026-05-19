"""chain-with-gates.py — build and run a chain programmatically.

Demonstrates the Python equivalent of the YAML chain spec at
``examples/chain-spec/sequential-4-step.yaml``. Ships in v1.0.

See:
    - docs/python-api.md §"Chain"
    - examples/chain-spec/sequential-4-step.yaml (the YAML twin)
"""

from __future__ import annotations

import sys
from pathlib import Path

from atlas_runner import Chain, Gate, Step


def build_chain() -> Chain:
    """Construct a four-step chain with file-does-not-match gates."""
    return Chain(
        chain_id="research-plan-execute-review",
        default_max_turns=250,
        steps=[
            Step(
                name="research",
                prompt_file=Path(".prompts/001-research/001-research.md"),
                max_turns=120,
                gate=Gate(
                    type="file_does_not_match",
                    path=Path(".prompts/001-research/SUMMARY.md"),
                    pattern="FAIL",
                ),
            ),
            Step(
                name="plan",
                prompt_file=Path(".prompts/002-plan/002-plan.md"),
                max_turns=180,
                gate=Gate(
                    type="file_does_not_match",
                    path=Path(".prompts/002-plan/SUMMARY.md"),
                    pattern="FAIL",
                ),
            ),
            Step(
                name="execute",
                prompt_file=Path(".prompts/003-execute/003-execute.md"),
                max_turns=500,
                gate=Gate(
                    type="file_does_not_match",
                    path=Path(".prompts/003-execute/SUMMARY.md"),
                    pattern="FAIL",
                ),
            ),
            Step(
                name="review",
                prompt_file=Path(".prompts/004-review/004-review.md"),
                max_turns=90,
            ),
        ],
    )


def main() -> int:
    chain = build_chain()
    results = chain.run()
    print(f"Chain completed: {len(results)} of {len(chain.steps)} steps ran")
    for r in results:
        print(f"  {r.run_id} — exit {r.exit_code} — session {r.session_id[:8]}")
    return 0 if all(r.succeeded for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
