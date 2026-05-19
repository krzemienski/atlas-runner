# Chain spec — YAML dialect reference

Declarative format for multi-step Atlas Runner runs. Locked decisions Q6 and Q12 in `../DECISIONS-LOCKED.md`: Atlas-Runner-native YAML, intentionally minimal, not derived from GitHub Actions / Tekton / Argo.

## Why a custom dialect

The CI-orchestrator formats carry concerns that do not map cleanly onto prompt chains: matrix builds, container images, artifact passing, complex conditional branching. Atlas Runner chain specs need three things: an ordered list of steps, optional gates between steps, optional adapter overrides per step. Anything else is noise.

## Schema

```yaml
version: 1                              # required; spec dialect version
name: my-chain                          # optional; human-readable chain id
description: One-line summary           # optional
default_max_turns: 250                  # optional; per-step override allowed

steps:                                  # required; at least one
  - name: step-name                     # required; unique within chain
    prompt_file: ./path/to/prompt.md    # required; relative or absolute
    adapter: raw-prompt-file            # optional; overrides format detection
    max_turns: 120                      # optional; overrides default_max_turns
    gate:                               # optional; evaluated after step completes
      type: file_does_not_match         # required if gate present
      path: ./out/summary.md            # required for file_* gate types
      pattern: "FAIL"                   # required for file_does_not_match
      # field_name + expected           # required for summary_field_equals
```

## Top-level fields

| Field | Type | Required | Default | Notes |
|---|---|---|---|---|
| `version` | int | yes | — | Spec dialect version. v1.0 ships `1`. Major bump on breaking changes. |
| `name` | string | no | auto | Logged in TUI header; used in run-id prefix |
| `description` | string | no | empty | Free text; shown in TUI |
| `default_max_turns` | int | no | 250 | Per-step `max_turns` overrides this |
| `steps` | list[Step] | yes | — | At least one step |

## Step fields

| Field | Type | Required | Default | Notes |
|---|---|---|---|---|
| `name` | string | yes | — | Unique within chain; used in log filenames |
| `prompt_file` | string (path) | yes | — | Relative paths resolve against the chain spec's directory |
| `adapter` | string | no | (auto-detect) | One of the registered adapter names; see `adapter-interface.md` |
| `max_turns` | int | no | `default_max_turns` | Per-step turn cap |
| `gate` | Gate | no | none | Evaluated after step; chain halts on failure |

## Gate types

Four gate types ship in v1.0:

### `file_exists`

```yaml
gate:
  type: file_exists
  path: ./out/artifact.json
```

Passes when the file at `path` exists and is non-empty.

### `file_does_not_match`

```yaml
gate:
  type: file_does_not_match
  path: ./.prompts/step-1/SUMMARY.md
  pattern: "FAIL"
```

Passes when the file exists AND does NOT contain a regex match for `pattern`. The most common gate type — used to halt chains on FAIL markers in step summaries.

### `exit_code_zero`

```yaml
gate:
  type: exit_code_zero
```

Passes when the step's `RunResult.exit_code == 0`. Cheapest gate. Used when the prompt doesn't produce structured output.

### `summary_field_equals`

```yaml
gate:
  type: summary_field_equals
  path: ./.prompts/step-1/SUMMARY.json
  field_name: status
  expected: PASS
```

Passes when the JSON at `path` has a top-level field `field_name` equal to `expected`. Most rigorous gate.

## Three canonical examples

### Single shot

The minimal valid chain. See [`../examples/chain-spec/single-shot.yaml`](../examples/chain-spec/single-shot.yaml).

```yaml
version: 1
name: single-shot-example
description: Smallest valid chain.

steps:
  - name: lone-prompt
    prompt_file: ./path/to/prompt.md
```

### Sequential 4-step

Four steps with `file_does_not_match` gates between every step. See [`../examples/chain-spec/sequential-4-step.yaml`](../examples/chain-spec/sequential-4-step.yaml).

### With conditional gates

All four v1.0 gate types in one chain. See [`../examples/chain-spec/with-conditional-gate.yaml`](../examples/chain-spec/with-conditional-gate.yaml).

## Invariants

| Invariant | Why |
|---|---|
| `version` always present | Future spec evolution requires version discrimination |
| Step `name` is unique within chain | Used as log filename suffix; collisions overwrite logs |
| Step `prompt_file` resolves at parse time | Catch typos before the run starts, not mid-chain |
| Gate `type` is a known value | Prevents silent skips from typos |
| Gate `path` resolves relative to the spec file (not the runner's CWD) | Chain specs should be portable |
| Steps run sequentially in declared order | Parallel-step DAG support lands in v2.0 per Q13 |

## Validation

The chain spec adapter validates the entire spec at parse time before running any step. Failures produce structured errors:

```
ChainSpecError: step 'plan' references missing prompt_file at line 14
  spec: examples/chain-spec/sequential-4-step.yaml
  file: ./.prompts/002-plan/002-plan.md (does not exist)
```

A JSON Schema artifact ships alongside `v1.0` per follow-up SPEC-001 (in `../DECISIONS-LOCKED.md`). The schema enables editor validation (YAML LSP integrations).

## Evolution policy

| Change type | How |
|---|---|
| Add an optional field to Step or top-level | Minor bump (v1.0 → v1.1) |
| Add a new gate type | Minor bump |
| Add a new top-level field | Minor bump |
| Make an optional field required | Major bump (v1 → v2) |
| Change the meaning of an existing field | Major bump |
| Remove a field | Major bump |

A v2 spec coexists with v1 — the chain-spec adapter reads `version:` and dispatches. v1 chains never break.

## Future fields (planned, not in v1.0)

| Field | Target | Sketch |
|---|---|---|
| `parallel:` (DAG executor) | v2.0 | A list of step groups that run concurrently |
| `loop:` (Ralph-style) | v2.0 | Recursive step that re-runs until a stop condition |
| `env:` per step | v1.x | Per-step env-var overrides |
| `model:` per step | v1.x | Per-step model override |
| `retry:` per step | v1.x | Bounded retry on gate failure |

Each of these would land via the evolution policy above — minor for additions, major if the existing shape changes.

## What chain specs are NOT

- **Not a workflow engine.** No matrix builds, no artifact passing between steps beyond what the filesystem already does, no parallel branches at v1.0.
- **Not a DSL.** No conditionals, no loops, no expressions — those add a runtime semantics that's hostile to reading specs in five seconds.
- **Not portable to non-Atlas-Runner tools.** This is a deliberate scope decision; CI orchestrators have their own formats.

## Cross-references

- [`../examples/chain-spec/`](../examples/chain-spec/) — runnable examples
- [`adapter-interface.md`](adapter-interface.md) — how the `chain-spec` adapter parses these
- [`python-api.md`](python-api.md) — `Chain.from_yaml()` consumes this format
- [`cli-reference.md`](cli-reference.md) — `atlas-runner chain <spec>` command
- [`../DECISIONS-LOCKED.md`](../DECISIONS-LOCKED.md) Q6 + Q12 — rationale
