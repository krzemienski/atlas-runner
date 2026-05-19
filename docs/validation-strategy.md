# Validation strategy

Atlas Runner inherits the WithAgents validation discipline. Three Iron Rules govern every change. The 8 log layers serve as the audit trail.

## The three Iron Rules

1. **No mocks.** Never create test doubles, stubs, fakes, in-memory adapters, or fixture servers when the real system is reachable. If a change touches the `claude -p` invocation surface, the change is validated by running against the real Anthropic API and capturing the resulting logs.

2. **No test files.** No `*.test.*`, no `*_test.*`, no `*.spec.*`, no `*Tests.*`. These patterns are not used in this repo. The runtime executes `claude -p` against real API endpoints; faking that surface produces tests that confirm the fake.

3. **Evidence or it didn't happen.** Every completion claim cites specific evidence: a session id, a log file path, a screenshot, a curl response body. Not "looks good," not "ran locally."

## Why this discipline

The pattern Atlas Runner extracts was authored across 5+ projects. Every project tried unit tests first. Every project hit the same failure mode: the unit tests passed and the real runtime broke. The variables that mattered (Anthropic API behavior, MCP tool ergonomics, `claude` CLI version quirks, terminal rendering, log fan-out timing) were precisely the variables the mocks elided.

The 8 log layers exist because they cover what unit tests cannot. They are the audit trail.

## The 8 layers as built-in validation surface

| Layer | What it proves |
|---|---|
| `<run-id>.raw.log` | The full byte stream from `claude` — proof that the binary was invoked and produced output |
| `<run-id>.jsonl` | Filtered stream-json events — proof that the output parsed as expected JSON |
| `<run-id>.events.jsonl` | Normalized event timeline — proof that the TUI consumed and processed events |
| `<run-id>.tools.csv` | One row per tool call — proof of which tools fired and in what order |
| `<run-id>.agents.jsonl` | Subagent lifecycle — proof of multi-agent activity (if any) |
| `<run-id>.tokens.csv` | Per-message usage — proof of cost shape |
| `<run-id>.errors.log` | Error-shaped events — proof of failure mode (if any) |
| `<run-id>.debug.log` | `claude --debug` stderr — proof of internal state during the run |
| `<run-id>.session` | Captured session id — proof that the session was real and resumable |
| `<run-id>.summary.json` | End-of-stream summary — proof of completion shape |

Every PR claim maps to one of these layers. "The chain runner halts on FAIL" is proved by `<run-id>.summary.json` containing the FAIL marker AND the absence of `<run-id-step-N+1>.*` files. "The TUI rendered all six panels" is proved by a screenshot. "The 4-step chain completed" is proved by four sets of log layers, one per step.

## What changes get validated how

### Bash CLI changes (`bin/atlas-runner`)

```
Evidence: a run against a real prompt, with all 8 logs attached
```

Capture before/after where possible. For env var changes, run the same prompt with each env value and diff the resulting logs.

### TUI changes (`scripts/claude_viz.py`)

```
Evidence: a screenshot of the running TUI + the resulting <run-id>.events.jsonl
```

Visual changes also require a comparison screenshot (before/after).

### Adapter changes (`src/atlas_runner/adapters/`)

```
Evidence: a real input the adapter consumes + the resulting Chain rendered as JSON
```

The v1.0 `--dry-run` flag prints the `Chain` as JSON without running it. Use that for adapter changes.

### Chain spec dialect changes

```
Evidence: three example chain specs that exercise the change + the resulting Chain JSON each
```

Plus a test that the JSON Schema artifact updates accordingly.

### Plugin manifest changes

```
Evidence: `claude plugin install` succeeds + the slash commands appear in claude's command list
```

### Python API changes

```
Evidence: a real invocation that exercises the change + the RunResult attributes
```

mypy passes (per CI). The signature change is reflected in `python-api.md`.

## Pipeline gates

Every PR goes through:

| Gate | Command | Purpose |
|---|---|---|
| Bash syntax | `bash -n bin/atlas-runner` | Catches syntax errors before runtime |
| Python lint | `ruff check src/` | Catches style + minor bugs |
| Python type-check | `mypy src/` | Catches type contract violations |
| Plugin manifest | `python3 -c "import json; json.load(open('.claude-plugin/plugin.json'))"` | Validates JSON shape |
| `pyproject.toml` parse | Build the wheel | Validates PEP 621 shape |
| Functional evidence | Reviewer reads PR description | Validates the change actually does what it claims |
| Maintainer review | GitHub branch protection | Human gate |

CI lands with the v1.0 milestone PR. Until then, gates run locally; PR descriptions cite the commands and outputs.

## ValidationForge integration

ValidationForge is the WithAgents product that codifies validation discipline. Atlas Runner integrates as follows:

- ValidationForge's `/validate` command produces evidence in a structured form
- Atlas Runner's 8 log layers are first-class evidence inputs
- ValidationForge's verdict (`PASS` / `FAIL`) gates a release

The exact integration shape is a v1.x follow-up. For v0.1, the integration is conceptual: Atlas Runner produces evidence; ValidationForge consumes it.

## Anti-patterns

### "I tested it manually and it works"

Not evidence. Cite the session id, the log file, the screenshot. If you tested manually, the logs are right there — paste them.

### "I added unit tests for the new function"

The validation discipline forbids unit tests for this codebase. Adding them is rejected at review. If the change needs validation, run the real system and capture logs.

### "I added a mock so I could test the network failure path"

No mocks. Use `--permission-mode plan` for failure-mode exploration, or disconnect from the network and capture the real failure logs.

### "Compilation success proves it works"

Compilation success proves the file parses. It does not prove the runtime behavior. Real-system validation is required.

### "I'll add evidence after merging"

Evidence before merge. The PR is the place where the change is reviewed; without evidence, there is nothing to review against.

## When unit tests would help

There is one legitimate exception: pure functions with no I/O, no environment dependency, no external state. For those, an `examples/` script that demonstrates input/output is more useful than a test file — it doubles as documentation.

If you find yourself wanting to test a pure helper, ask: would an `examples/` demo script be better? Usually yes.

## The author's confession

The validation discipline exists because the author repeatedly built sophisticated test suites that passed while real users hit basic breakage. The 8 log layers are scar tissue from that experience. They cover what tests do not.

Evidence or it didn't happen.

## Cross-references

- [`../CONTRIBUTING.md`](../CONTRIBUTING.md) — the workflow that enforces this
- [`../SECURITY.md`](../SECURITY.md) — disclosure process
- [`cli-reference.md`](cli-reference.md) §"Log layers" — what each layer captures
- [`tui-spec.md`](tui-spec.md) — TUI behavior reference
- [`../PRD.md`](../PRD.md) §17 — the 28 acceptance criteria
