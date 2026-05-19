# Python API reference

Target contract for v1.0. The Python public API at v0.1 is a skeleton — every public method raises `NotImplementedError` pointing at this milestone. The skeleton documents the shape the v1.0 implementation will fill.

## Module surface

```python
from atlas_runner import (
    Runner,        # single-prompt invocation
    Chain,         # multi-step orchestration
    Step,          # one prompt + one optional gate
    Gate,          # the four gate types
    RunResult,     # what a run returns
    run,           # top-level convenience
    __version__,   # current package version
)
```

All seven are exported from `src/atlas_runner/__init__.py`.

## `run(prompt_or_chain, **kwargs) → RunResult | list[RunResult]`

Top-level convenience entry. Accepts a path, a `Chain` instance, or a dict matching the chain-spec dialect.

```python
from atlas_runner import run

# Single prompt
result = run("path/to/prompt.md")
print(result.session_id, result.run_id)

# YAML chain spec
results = run("path/to/chain.yaml")  # returns list[RunResult]

# Chain instance
results = run(my_chain)

# Override defaults via kwargs
result = run("prompt.md", model="claude-sonnet-4-6", max_turns=500, tui=False)
```

Forwards `**kwargs` to `Runner` for single prompts and to `Chain.run()` for chains.

## `Runner`

Single-prompt headless runner.

```python
@dataclass
class Runner:
    model: str = "claude-opus-4-7"
    max_turns: int = 250
    permission_mode: str = "acceptEdits"
    log_dir: Path = Path("./logs")
    run_id: str | None = None
    tui: bool = True
    extra_dirs: list[Path] = field(default_factory=list)

    def run(self, prompt_file: Path | str) -> RunResult: ...
    def resume(self, session_id: str) -> RunResult: ...
```

### Example: minimal

```python
from pathlib import Path
from atlas_runner import Runner

runner = Runner()
result = runner.run("prompt.md")
print(result.session_id)
```

### Example: configured

```python
runner = Runner(
    model="claude-opus-4-7",
    max_turns=120,
    permission_mode="plan",
    log_dir=Path("/var/log/atlas"),
    tui=False,
    extra_dirs=[Path("/repo/a"), Path("/repo/b")],
)
result = runner.run(Path("analyze.md"))

if result.succeeded:
    print(f"session={result.session_id}")
    print(f"logs={result.log_dir}/{result.run_id}.*")
```

### Example: resume

```python
session_id = Path("logs/run-20260519-143412.session").read_text().strip()
runner = Runner()
result = runner.resume(session_id)
```

## `Chain`, `Step`, `Gate`

Multi-step orchestration. `Chain` is a list of `Step` objects with optional `Gate` between steps.

```python
@dataclass
class Chain:
    steps: list[Step]
    default_max_turns: int = 250
    chain_id: str | None = None

    @classmethod
    def from_yaml(cls, path: Path | str) -> "Chain": ...

    @classmethod
    def from_anneal(cls, plan_dir: Path | str) -> "Chain": ...

    def run(self) -> list[RunResult]: ...
```

### Example: imperative chain

```python
from pathlib import Path
from atlas_runner import Chain, Step, Gate

chain = Chain(
    chain_id="research-plan-execute",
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
            gate=Gate(type="exit_code_zero"),
        ),
        Step(
            name="execute",
            prompt_file=Path(".prompts/003-execute/003-execute.md"),
            max_turns=500,
        ),
    ],
)

results = chain.run()
for r in results:
    print(f"{r.run_id} — {'PASS' if r.succeeded else 'FAIL'}")
```

### Example: from YAML

```python
chain = Chain.from_yaml("chain.yaml")
results = chain.run()
```

The YAML dialect is documented at [`chain-spec.md`](chain-spec.md).

### Example: from an Anneal plan directory

```python
chain = Chain.from_anneal("/path/to/anneal-runs/temper-20260422-productize-anneal/")
results = chain.run()
```

The `anneal` adapter walks `phase-*.md` files, sorts by phase number, produces one `Step` per phase. Phase verdict files become gates if present.

## `Step`

One step in a chain.

```python
@dataclass
class Step:
    name: str
    prompt_file: Path
    adapter: str | None = None
    max_turns: int | None = None
    gate: Gate | None = None
```

- `adapter`: override format detection (e.g., force `"anneal"` for a non-conforming path)
- `max_turns`: overrides the chain's `default_max_turns`
- `gate`: evaluated after this step completes; if it fails, the chain halts

## `Gate`

The four gate types.

```python
GateType = Literal[
    "file_exists",
    "file_does_not_match",
    "exit_code_zero",
    "summary_field_equals",
]

@dataclass
class Gate:
    type: GateType
    path: Path | None = None
    pattern: str | None = None
    field_name: str | None = None
    expected: Any = None

    def evaluate(self, run_result: RunResult) -> bool: ...
```

### Gate type reference

| Type | Required fields | Passes when |
|---|---|---|
| `file_exists` | `path` | the file at `path` exists and is non-empty |
| `file_does_not_match` | `path`, `pattern` | the file exists and does NOT contain a match for `pattern` (regex) |
| `exit_code_zero` | none | the step's `RunResult.exit_code == 0` |
| `summary_field_equals` | `path` (to JSON), `field_name`, `expected` | the JSON at `path` has a top-level field `field_name` equal to `expected` |

## `RunResult`

What every run returns.

```python
@dataclass
class RunResult:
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
    def succeeded(self) -> bool: ...  # exit_code == 0 AND session_id captured
```

## Async patterns (v1.0)

For embedding in async workflows (Claude Agent SDK, asyncio servers), the v1.0 API exposes a non-blocking variant:

```python
import asyncio
from atlas_runner import run

async def main():
    # asyncio.to_thread keeps the event loop responsive
    result = await asyncio.to_thread(run, "prompt.md", tui=False)
    return result

asyncio.run(main())
```

A native `async` variant is planned for v1.x:

```python
from atlas_runner import arun  # planned v1.x

async def main():
    result = await arun("prompt.md")
```

Until then, `asyncio.to_thread(run, ...)` is the supported pattern.

## Claude Agent SDK composition

The full example lives at [`../examples/python-api/agent-sdk-composition.py`](../examples/python-api/agent-sdk-composition.py). The pattern:

```python
import asyncio
from atlas_runner import run

async def delegate_subtask(prompt_file):
    result = await asyncio.to_thread(run, prompt_file, tui=False)
    return {
        "succeeded": result.succeeded,
        "session_id": result.session_id,
        "summary": result.summary,
    }

# Spawn N parallel headless sub-runs from inside an SDK workflow
async def main():
    results = await asyncio.gather(*(
        delegate_subtask(p) for p in ["a.md", "b.md", "c.md"]
    ))
```

Each sub-run gets its own session id and its own 8 log layers.

## Errors

| Exception | When it fires |
|---|---|
| `FileNotFoundError` | prompt file missing |
| `AdapterError` | the adapter rejected the input (see [`adapter-interface.md`](adapter-interface.md)) |
| `ChainGateFailure` | a gate evaluated to `False`; chain halts; partial results returned |
| `subprocess.CalledProcessError` | the underlying `claude` invocation failed unexpectedly |

`ChainGateFailure` carries the partial `list[RunResult]` on the exception's `results` attribute — chains halt cleanly, no work is lost.

## Type stubs

Atlas Runner ships with `py.typed` per PEP 561. mypy / pyright pick up the types automatically.

## Cross-references

- [`../examples/python-api/`](../examples/python-api/) — runnable examples
- [`chain-spec.md`](chain-spec.md) — YAML dialect that `Chain.from_yaml` parses
- [`adapter-interface.md`](adapter-interface.md) — how adapters convert input to `Chain`
- [`cli-reference.md`](cli-reference.md) — bash equivalent
- [`../PRD.md`](../PRD.md) §11 — full Python API rationale
