# Architecture

How Atlas Runner is wired internally. Component diagram, dataflow, and the key design lines.

## Component diagram

```
   ┌─────────────────────────────────────────────────────────────────┐
   │                         USER ENTRY                              │
   │  bash CLI         Python API        Claude Code plugin slash    │
   │  atlas-runner     atlas_runner.run  /atlas-runner:run + :chain  │
   └────────────┬─────────────┬─────────────────┬───────────────────┘
                │             │                 │
                ▼             ▼                 ▼
   ┌─────────────────────────────────────────────────────────────────┐
   │                         ADAPTERS                                │
   │   raw-prompt-file · chain-spec · withagents-prompts             │
   │   create-meta-prompts · stdin · anneal                          │
   │   (each: detect(input) → bool, to_chain(input) → Chain)         │
   └────────────────────────────┬────────────────────────────────────┘
                                │  Chain (Step × N + Gate × N-1)
                                ▼
   ┌─────────────────────────────────────────────────────────────────┐
   │                       CORE RUNTIME                              │
   │   Runner   — single-prompt invocation                           │
   │   Chain    — multi-step orchestration                           │
   │   Step     — one prompt + one optional gate                     │
   │   Gate     — file_exists · file_does_not_match ·                │
   │              exit_code_zero · summary_field_equals              │
   └────────────────────────────┬────────────────────────────────────┘
                                │  claude -p invocation per step
                                ▼
   ┌─────────────────────────────────────────────────────────────────┐
   │                  PROCESS PIPELINE (bash)                        │
   │                                                                 │
   │   claude --output-format stream-json ─┐                         │
   │   --include-partial-messages          │                         │
   │   --verbose --debug                   │                         │
   │                                       │                         │
   │   stdout ─→ tee raw.log               │                         │
   │           ─→ grep '^{' ─→ tee jsonl   │                         │
   │                       ─→ jq session   │ session.id capture      │
   │                       ─→ claude_viz.py (TUI + 6 derived layers) │
   │   stderr ─→ tee debug.log                                       │
   └────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
   ┌─────────────────────────────────────────────────────────────────┐
   │                       OUTPUT LAYERS                             │
   │                                                                 │
   │  raw.log     ── every byte from claude stdout                   │
   │  jsonl       ── filtered to JSON-only events                    │
   │  events.jsonl── normalized timeline (TUI-derived)               │
   │  tools.csv   ── one row per tool_use                            │
   │  agents.jsonl── subagent spawn/result/completion                │
   │  tokens.csv  ── per-message token usage                         │
   │  errors.log  ── anything error-shaped                           │
   │  debug.log   ── claude --debug stderr                           │
   │  session     ── single line: captured session id                │
   │  summary.json── full run summary at end-of-stream               │
   └─────────────────────────────────────────────────────────────────┘
```

## Dataflow

1. **User entry.** The user invokes `atlas-runner` via bash, Python, or a Claude Code slash command. All three paths converge on the core library.

2. **Format detection or explicit adapter.** If `--format` was passed, that adapter is selected. Otherwise the adapter list is walked and the first adapter whose `detect()` returns `True` wins.

3. **Adapter produces a `Chain`.** Even a single-prompt invocation produces a one-step chain. The core does not have a separate "single prompt" code path — uniformity wins.

4. **Core iterates the steps.** For each step:
   - Format the `claude -p` command with flags (model, max-turns, permission mode, add-dir entries)
   - Spawn the bash pipeline (or its Python equivalent in v1.0)
   - Stream stdout through `tee` to `raw.log`
   - Filter JSON-only lines through `tee` to `jsonl`
   - Fan out to `jq` (for session id) and to `claude_viz.py` (for TUI + derived layers)
   - Capture exit code
   - Evaluate the optional gate
   - Halt the chain on gate failure or continue to next step

5. **Output landing.** The 8 log layers + `.session` + `.summary.json` land under `LOG_DIR` named `<run-id>.<layer>`. The user (or downstream tooling) reads from disk.

## The adapter interface

Two methods, one registration:

```python
class Adapter(Protocol):
    name: str
    description: str

    def detect(self, input_path: Path | str) -> bool:
        """Cheap filesystem-only check. No parsing."""
        ...

    def to_chain(self, input_path: Path | str) -> Chain:
        """Parse and produce a Chain."""
        ...
```

Registration: add one import line to `src/atlas_runner/adapters/__init__.py`. That's it.

Six built-in adapters at v1.0 per DECISIONS-LOCKED.md Q11:

| Adapter | Detects | Produces |
|---|---|---|
| `raw-prompt-file` | Any file, not .yaml/.yml | One-step `Chain` |
| `chain-spec` | `.yaml` with top-level `steps:` | N-step `Chain` from YAML |
| `withagents-prompts` | `.prompts/{N}-*` directory | N-step `Chain` walking sequence |
| `create-meta-prompts` | Single `00N-*-*` dir with `completed/` subfolder | One-step `Chain` |
| `stdin` | Input is `"-"` | One-step or N-step depending on stdin format |
| `anneal` | Directory with `phase-NN-*.md` files | N-step `Chain` sorted by phase number |

The deferred adapters (ralph-loop, oh-my-claudecode-autopilot, kiro, spec-kit) ship in v1.x after the v1.1 repo cutover stabilizes.

## The TUI fan-out

The `scripts/claude_viz.py` script is both the visual layer and the writer for the six derived log layers. It receives the filtered jsonl stream on stdin and:

| Output | Where it writes | Trigger event types |
|---|---|---|
| TUI panels | terminal | every parsed event |
| `events.jsonl` | disk | every normalized event |
| `tools.csv` | disk | `tool_use` and `tool_result` |
| `agents.jsonl` | disk | subagent spawn / result / completion |
| `tokens.csv` | disk | every `message` with `usage` |
| `errors.log` | disk | events with error indicators |
| `summary.json` | disk | end-of-stream |

The TUI itself is composed of eight panels:

```
   ┌──────────────────────────────────────────────────────────────┐
   │  Header — run-id · model · session · elapsed                 │
   ├────────────────────────────┬─────────────────────────────────┤
   │  Progress                  │  Tool counts                    │
   │  Turn N/MAX_TURNS          │  Read · Write · Bash · Grep …   │
   ├────────────────────────────┴─────────────────────────────────┤
   │  Recent tools              │  Subagents                      │
   │  last N tool_use events    │  spawn/result/completion feed   │
   ├────────────────────────────┴─────────────────────────────────┤
   │  Tokens                    │  Errors                         │
   │  input · output · cache    │  most recent error_log entries  │
   ├──────────────────────────────────────────────────────────────┤
   │  Last text                                                   │
   │  most recent assistant message                               │
   └──────────────────────────────────────────────────────────────┘
```

Full panel reference: [`tui-spec.md`](tui-spec.md).

## Distribution topology

Three artifacts, one source:

```
        ┌─────────────────────────────┐
        │     atlas-runner repo       │
        │  github.com/krzemienski/    │
        │       atlas-runner          │
        └──────────┬──────────────────┘
                   │
       ┌───────────┼───────────┐
       │           │           │
       ▼           ▼           ▼
   ┌───────┐  ┌────────────┐  ┌─────────────────┐
   │ pypi  │  │ Claude     │  │ git clone       │
   │ wheel │  │ Code       │  │ (from source)   │
   │       │  │ plugin     │  │                 │
   └───────┘  └────────────┘  └─────────────────┘
```

The pypi wheel bundles `bin/atlas-runner` + `scripts/claude_viz.py` inside the package directory and exposes them via the console-script shim defined in `pyproject.toml`.

The Claude Code plugin uses the same wheel under the hood; `.claude-plugin/plugin.json` declares the `/atlas-runner:run` and `/atlas-runner:chain` commands.

The from-source path is for contributors. `pip install -e '.[tui]'` from a clone gives an editable install — edits take effect without reinstall.

## Technology choices

| Choice | Why |
|---|---|
| **Bash for the v0.1 driver** | The pattern was authored as bash. v0.1 ships exactly what was proven in production across 5+ projects. |
| **`rich` for the TUI** | Industry standard for Python terminal UIs. Already a dependency of many tools the target audience uses. |
| **`jq` for jsonl fanout** | Stable, available everywhere, faster than spinning up Python for one-line filters. |
| **PyYAML for chain specs** | YAML is the locked format per DECISIONS-LOCKED.md Q6. PyYAML is the standard parser. |
| **Hatchling for the build backend** | Modern, fast, no `setup.py` required. |
| **`hatch.build.force-include` for the bash bundle** | Lets the wheel ship `bin/` and `scripts/` content while keeping the Python source under `src/atlas_runner/`. |
| **Python ≥ 3.10** | `tomllib`, modern type syntax, `match` statements |
| **MIT license** | Brand-wide default, no friction for downstream use |

## Where the core / adapter / output split shows up in code

```
src/atlas_runner/
├── __init__.py              ── public API surface
├── _version.py              ── single source of version
├── core/
│   ├── __init__.py
│   ├── runner.py            ── Runner class
│   └── chain.py             ── Chain, Step, Gate
├── adapters/                ── format-specific knowledge lives here
│   ├── __init__.py
│   ├── base.py              ── Adapter protocol
│   ├── raw_prompt_file.py
│   ├── chain_spec.py
│   ├── withagents_prompts.py
│   ├── create_meta_prompts.py
│   ├── stdin.py
│   └── anneal.py
├── tui/                     ── visual layer
│   ├── __init__.py
│   └── viz.py               ── wraps scripts/claude_viz.py in v0.1
└── cli.py                   ── Python CLI entry
```

The boundaries are deliberate. Core knows about `Chain` / `Step` / `Gate`. It does not know about `.prompts/` or YAML. Adapters know about file formats. They do not know about `claude -p`. The TUI knows about events. It does not know about adapters.

If you find yourself reaching across these boundaries when contributing, that's a smell — file an issue first.

## Versioning and compatibility

| Component | Stability at v1.0 | Breaking-change policy |
|---|---|---|
| `bin/atlas-runner` env var contract | Stable | Bump major. Keep deprecated vars working for one minor. |
| Python public API (`Runner`, `Chain`, `Step`, `Gate`, `run()`) | Stable | Bump major. Provide migration shims for one minor. |
| `Adapter` protocol | Stable | Bump major. Adapter authors get one minor's notice. |
| YAML chain spec dialect | Stable | Bump major for spec version (the YAML `version: 1` field). |
| 8 log layer formats | Stable | Layers can be added but not removed or renamed in a minor. |
| TUI panel layout | Refined | Visual tweaks land in minors. Structural changes wait for majors. |
| Plugin slash commands | Stable | Same policy as Python API. |

## Where to read next

- [`SYSTEM-DESIGN.md`](SYSTEM-DESIGN.md) — scope, non-functional requirements, principles
- [`adapter-interface.md`](adapter-interface.md) — full adapter contract
- [`chain-spec.md`](chain-spec.md) — YAML dialect reference
- [`cli-reference.md`](cli-reference.md) — every env var and flag
- [`python-api.md`](python-api.md) — Python API contract (v1.0 target)
- [`tui-spec.md`](tui-spec.md) — TUI panel reference
- [`../PRD.md`](../PRD.md) §6 — full architecture rationale
