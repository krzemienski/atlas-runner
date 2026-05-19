# Python API examples

Target shape for v1.0. The bash CLI (`bin/atlas-runner`) is the v0.1 production surface.

| File | What it shows |
|---|---|
| [`basic-usage.py`](basic-usage.py) | Minimal `Runner` invocation — single prompt, default flags |
| [`chain-with-gates.py`](chain-with-gates.py) | `Chain` + `Step` + `Gate` built imperatively in Python |
| [`agent-sdk-composition.py`](agent-sdk-composition.py) | Atlas Runner inside a Claude Agent SDK async workflow |

## When to use the Python API

- You're composing Atlas Runner inside a larger Python program (notably, inside a Claude Agent SDK tool or hook).
- You want typed `RunResult` objects rather than parsing the 8 log layers yourself.
- You want to build chains programmatically rather than hand-authoring YAML.

If your workflow is shell-driven, the bash CLI at [`../../bin/atlas-runner`](../../bin/atlas-runner) is the more direct surface.

## API reference

See [`../../docs/python-api.md`](../../docs/python-api.md) for the full class signatures and method docs. PRD §11 has the deeper rationale and AC-28 lists the typed-result acceptance gate.
