# Adapter interface

Adapters translate convention-specific inputs into core types. The core runtime (`Runner`, `Chain`, `Step`, `Gate`) does not know about prompt conventions. Adapters do.

## The contract

Two methods. One protocol. One registration line.

```python
from typing import Protocol, runtime_checkable
from pathlib import Path
from atlas_runner.core.chain import Chain


@runtime_checkable
class Adapter(Protocol):
    name: str           # adapter identifier
    description: str    # one-line description

    def detect(self, input_path: Path | str) -> bool:
        """Cheap filesystem-only check. No parsing."""

    def to_chain(self, input_path: Path | str) -> Chain:
        """Produce a Chain ready for execution."""
```

That's it. Implementations live in `src/atlas_runner/adapters/`. The full protocol definition is at [`../src/atlas_runner/adapters/base.py`](../src/atlas_runner/adapters/base.py).

## The six v1.0 adapters

Locked in `../DECISIONS-LOCKED.md` Q11.

### `raw-prompt-file`

Any file at any path. The fallback adapter.

```python
detect:    is a regular file, not .yaml/.yml
to_chain:  one-step Chain wrapping the file
```

Use case: ad-hoc prompts, scratch files, files outside any convention.

### `chain-spec`

Declarative YAML chain spec.

```python
detect:    extension is .yaml or .yml AND first 200 chars contain "steps:"
to_chain:  parse YAML, validate against schema, construct Chain
```

Use case: multi-step orchestration with gates. The canonical multi-step format.

### `withagents-prompts`

The `.prompts/{N}-{topic}-{purpose}/` directory convention from the `anthropic-skills:create-meta-prompts` skill.

```python
detect:    directory matching .prompts/ OR a single 00N-* subdirectory
to_chain:  walk numbered subdirectories, one Step per .prompts/00N-*/00N-*.md
```

Use case: Atlas Runner running its own meta-prompt convention.

### `create-meta-prompts`

Output of the create-meta-prompts skill — a single directory with a same-named `.md` and a `completed/` subdirectory.

```python
detect:    directory containing both {dirname}.md AND completed/ subdirectory
to_chain:  one-step Chain reading the .md
```

Use case: handing the output of `create-meta-prompts` directly to Atlas Runner without manual wiring.

### `stdin`

Piped input.

```python
detect:    input is the literal string "-"
to_chain:  read stdin, sniff format (YAML-with-steps vs raw), produce Chain
```

Use case: composing Atlas Runner inside shell pipelines.

```bash
generate-prompt | PROMPT_FILE=- atlas-runner
```

### `anneal`

Anneal plan directory ingestion. Locked as first-class integration per Q14.

```python
detect:    directory containing at least one phase-NN-*.md file
to_chain:  sort phase-* files numerically, produce one Step per phase
```

Use case: executing an Anneal plan end-to-end with one command.

```bash
atlas-runner --from-anneal /path/to/anneal-runs/temper-20260422-productize-anneal/
```

## Adapter resolution

When the user invokes Atlas Runner, the adapter resolution path:

1. If `--adapter <name>` is explicit, use that adapter (skip detection)
2. Otherwise, walk the registered adapter list in order
3. The first adapter whose `detect()` returns `True` wins
4. If no adapter detects, exit code 2 with "no adapter recognized this input"

Detection order is the registration order in `src/atlas_runner/adapters/__init__.py`. More specific adapters register first; `raw-prompt-file` registers last as the fallback.

## Writing a new adapter

Five steps. The adapter interface is intentionally tiny so contribution friction stays low.

### Step 1 — pick a name and registration order

Names are kebab-case. Registration order matters: your adapter's `detect()` should fire only when it's unambiguously the right answer. Detection should be cheap (no file parsing) so misordered registration is forgiving.

### Step 2 — implement `detect` and `to_chain`

```python
# src/atlas_runner/adapters/my_convention.py
from pathlib import Path
from atlas_runner.core.chain import Chain, Step, Gate

name = "my-convention"
description = "Description for atlas-runner --list-adapters output."


def detect(input_path):
    p = Path(input_path)
    # Filesystem checks only. No reading file contents.
    return p.is_dir() and (p / "my-marker.toml").is_file()


def to_chain(input_path):
    p = Path(input_path)
    # Now you can parse — detect already confirmed shape
    # Produce a Chain
    return Chain(
        chain_id=p.name,
        steps=[
            Step(name=f"step-{i}", prompt_file=...) for i in range(...)
        ],
    )
```

### Step 3 — register it

Add to `src/atlas_runner/adapters/__init__.py`:

```python
from atlas_runner.adapters import my_convention

REGISTERED_ADAPTERS = [
    # ...specific adapters first...
    my_convention,
    raw_prompt_file,  # always last as fallback
]
```

### Step 4 — document it

Add a row to the table in this file. Add an example under `examples/`. Update `../CHANGELOG.md`.

### Step 5 — open the PR

Per `../CONTRIBUTING.md`: evidence required. Run your adapter against a real input, attach the resulting `.summary.json`.

## Adapter registration as discovery surface

`atlas-runner --list-adapters` (planned for v1.0) prints registered adapters:

```
$ atlas-runner --list-adapters
NAME                  DESCRIPTION
raw-prompt-file       Any prompt file at any path
chain-spec            Declarative YAML chain spec (Atlas Runner native dialect)
withagents-prompts    The .prompts/{N}-{topic}-{purpose}/ convention
create-meta-prompts   Output of anthropic-skills:create-meta-prompts skill
stdin                 Piped input via standard input
anneal                Anneal plan directory (phase-NN-*.md files)
my-convention         Description for atlas-runner --list-adapters output.
```

## Adapter testing

Per the validation discipline in `../CONTRIBUTING.md`: no test files, no mocks. The validation surface for an adapter is a runnable example.

```bash
# Capture before/after
atlas-runner --adapter my-convention --dry-run /path/to/example
# Show the produced Chain in JSON; user inspects visually.
```

A `--dry-run` flag (planned for v1.0) prints the resolved `Chain` as JSON without invoking `claude -p`. Adapter PRs include a dry-run snapshot as evidence.

## Deferred adapters (v1.x)

Locked in `../DECISIONS-LOCKED.md` Q7, Q8, Q11.

| Adapter | Status | Convention |
|---|---|---|
| `ralph-loop` | Deferred to v1.1 (post-cutover) | Ralph self-referential loop config |
| `oh-my-claudecode-autopilot` | Deferred to v1.x | OMC autopilot config |
| `kiro` | Deferred to v1.x | kiro convention |
| `spec-kit` | Deferred to v1.x | spec-kit convention |

Each of these has an open follow-up ID in the registry. Contributors can ship them earlier with maintainer alignment.

## Anti-patterns

- **Parsing file contents inside `detect()`.** Detection should be filesystem-only. Parsing in `detect` makes adapter resolution slow and brittle.
- **Returning an empty Chain from `to_chain`.** Empty chains are silent failures. Raise `AdapterError` with a clear message.
- **Hardcoding paths inside an adapter.** Adapters receive `input_path` and resolve all paths relative to it. Hardcoded paths break portability.
- **Catching `OSError` and returning False.** If the filesystem is in an unrecoverable state, propagate; the bash driver handles it.

## Cross-references

- [`../src/atlas_runner/adapters/base.py`](../src/atlas_runner/adapters/base.py) — the `Adapter` protocol
- [`../src/atlas_runner/adapters/`](../src/atlas_runner/adapters/) — the six built-in adapters
- [`chain-spec.md`](chain-spec.md) — the format `chain-spec` adapter consumes
- [`../CONTRIBUTING.md`](../CONTRIBUTING.md) — contribution workflow for new adapters
- [`../DECISIONS-LOCKED.md`](../DECISIONS-LOCKED.md) Q11, Q14 — rationale + roster
