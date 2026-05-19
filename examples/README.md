# Atlas Runner examples

| Directory | What's inside |
|---|---|
| [`chain-spec/`](chain-spec/) | YAML chain-spec examples (single shot · sequential 4-step · conditional gates) |
| [`chain-runner/`](chain-runner/) | Bash-driven chain runner examples (the v0.1 equivalent of a chain spec) |
| [`python-api/`](python-api/) | Python API usage examples — target shape for v1.0 |
| [`prompt-chains/`](prompt-chains/) | Real-world prompt chains used to drive Atlas Runner — including the four-prompt brand-voice v1.2 chain |

## What's runnable today (v0.1)

The bash runners in `chain-runner/` and `bin/atlas-runner` directly. The YAML chain specs and Python API examples document the v1.0 target shape.

## How the examples nest

`prompt-chains/` holds the actual prompt files. `chain-runner/` holds the bash wrapper that invokes them sequentially. `chain-spec/` shows the YAML format that will replace bash wrappers in v1.0. `python-api/` shows the Python equivalent for SDK composition.

Pick the surface that matches your workflow.
