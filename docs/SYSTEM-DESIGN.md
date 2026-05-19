# System design

The high-level shape of Atlas Runner: what it is, what it isn't, the principles that govern every design call.

## System context

Atlas Runner sits between a user's prompt or chain spec and the Anthropic Claude API (accessed via the `claude` Code CLI). It is a runtime wrapper — it does not generate prompts, it does not validate output, it does not vote on results. It runs what it's given and captures every byte that comes back.

```
  User                                       Anthropic
   │                                            ▲
   ▼                                            │
   Prompt / chain spec / DAG  ─→  Atlas  ──→  claude -p
                                  Runner       │
                                    │          ▼
                                    │       stream-json
                                    ▼          │
                                  8 log    ←───┘
                                  layers
                                    │
                                    ▼
                                 Live TUI
```

Atlas Runner's only network egress in v1.0 is via `claude` to the Anthropic API. No telemetry. No usage analytics. Logs stay local.

## Scope

In scope for v1.0:

- Single-prompt headless runs against `claude -p`
- Declarative YAML chain specs with sequential steps + four gate types
- Six built-in adapters covering the most common prompt conventions
- Live `rich`-based TUI dashboard with eight panels
- Session id capture and one-command resume
- Distribution as both a Claude Code plugin and a pypi package
- Python API contract (skeleton at v0.1, native at v1.0)

Out of scope:

- Prompt authoring or generation (use `anthropic-skills:create-meta-prompts` or write by hand)
- Plan generation (use Anneal)
- Output validation (use ValidationForge)
- Consensus voting (use Multi-Agent Consensus or Crucible)
- Session log mining or content extraction (downstream of Atlas Runner)
- Hosted / remote mode (deferred to v2.x)
- Remote telemetry of any kind (deferred to v1.x if revived; off by default)

## Primary use cases

| Use case | User | Surface |
|---|---|---|
| Run a single prompt unattended overnight | Solo agentic developer | `PROMPT_FILE=p.md atlas-runner` + `NO_TUI=1` |
| Run a 4-step PR-prep chain with manual gate between steps | Solo agentic developer | bash chain runner (see `examples/chain-runner/`) |
| Compose Atlas Runner inside a Claude Agent SDK workflow | Platform engineer | Python `atlas_runner.run()` (v1.0) |
| Execute an Anneal plan directory phase-by-phase | Anyone using Anneal | `atlas-runner --from-anneal <dir>` (v1.0) |
| Live-monitor a long agentic run | Anyone | TUI on by default |
| Resume a crashed run from the captured session id | Anyone | `RESUME_ID=<id> atlas-runner` |

The PRD §17 acceptance criteria pin 28 specific checks against these surfaces. v0.1 covers the bash CLI subset; v1.0 covers the full surface.

## Non-functional requirements

### Latency

| Operation | Target |
|---|---|
| Cold start to first event streaming into TUI | < 2 s `[ACCEPTANCE TARGET — measure in v1.0]` |
| Log fan-out write per event | < 1 ms `[ACCEPTANCE TARGET — measure in v1.0]` |
| Resume by session id (start to first event) | < 3 s `[ACCEPTANCE TARGET — measure in v1.0]` |

The latency budget assumes a local install (no network beyond what `claude -p` does). Hosted mode (deferred) would inherit network latency.

### Log fan-out reliability

Every event from `stream-json` must land in exactly one of the 8 layers (raw, jsonl, events, tools, agents, tokens, errors, debug). The Python TUI is the writer for events/tools/agents/tokens/errors/summary; the bash pipeline tees raw and filters jsonl + debug.

Acceptance criterion AC-04 (PRD §17): all 8 log files plus `.summary.json` and `.session` exist and are non-empty after any successful run.

### Session resume correctness

Acceptance criterion AC-03: `<run-id>.session` contains a valid Claude session id matching `[a-f0-9-]{36}` after any successful run, and `RESUME_ID=$(cat ...) atlas-runner` re-invokes `claude` with `--resume`.

### TUI responsiveness

The TUI must remain responsive under the burst load of a fast-streaming agent (multiple events per second). PRD §12: 100x40 terminal minimum, panels degrade gracefully on smaller terminals.

## Key design principles

### 1. Format-agnostic core, convention-aware adapters

The core runtime does not know what a `.prompts/` directory looks like, what an Anneal plan directory looks like, or what a YAML chain spec contains. Adapters translate convention-specific inputs into the core types (`Chain`, `Step`, `Gate`). New convention = new adapter, never modifying core. See [`adapter-interface.md`](adapter-interface.md).

### 2. The eight log layers are the audit trail

Validation discipline (no mocks, no test files) means the logs themselves are the evidence. Every operation produces evidence. The 8 layers are designed so that a reader can reconstruct what happened from the files alone, without rerunning the agent. See [`validation-strategy.md`](validation-strategy.md).

### 3. Local-first, no surprises

No remote telemetry. No usage analytics. No phone-home. The user owns every byte of state. This is locked in DECISIONS-LOCKED.md S1 and inherited by every subsystem. Hosted mode is explicitly deferred — when it returns, it returns with its own threat model.

### 4. Bash + Python coexist on equal terms

The bash CLI and the Python package share one library boundary. The Python package is not a "wrapper" around bash — it implements the same contract natively at v1.0. v0.1 ships bash as the production surface and Python as a documented skeleton.

### 5. Cockpit, not poster

The TUI is dense, information-rich, designed for an operator monitoring real work. Eight panels. No marketing chrome. No animations beyond what `rich` provides for streaming state. The visual stance is borrowed from the WithAgents design system — see PRD §12.

### 6. Adapters are the contribution boundary

Most external contributions land as new adapters. The interface is small (two methods), the registration is one entry, and v1.0 ships six built-in adapters with deliberate gaps for community ones. The deferred list (ralph-loop, oh-my-claudecode-autopilot, kiro, spec-kit) is the upgrade path.

## Constraints

- **Python ≥ 3.10** — for `tomllib` and modern type syntax. Per PRD §6.
- **Bash ≥ 4** — for associative arrays in chain runner examples. macOS 3.2 default works for `bin/atlas-runner` itself but breaks some chain-runner patterns.
- **MIT license** — per DECISIONS-LOCKED.md Q9.
- **No mocks, no test files** — per validation discipline.
- **`claude` CLI is upstream** — Atlas Runner does not vendor or fork `claude`; if the upstream changes its output format, Atlas Runner must adapt within one minor version.
- **Operating systems** — macOS and Linux are first-class in v1.0. Windows via WSL only.

## Failure modes

| Failure | Detection | Recovery |
|---|---|---|
| `claude` not on PATH | bin check at startup | exit code 2, clear error message |
| `python3` missing | bin check at startup | exit code 2 |
| `jq` missing | bin check at startup | exit code 2 |
| Prompt file unreadable | preflight read | exit code 2, path printed |
| `claude` auth failure | empty `<run-id>.session`, non-zero exit | resume hint not printed (no session id captured) |
| TUI crash | `rich` exception | log to `<run-id>.errors.log`, continue capturing other layers |
| Network drop mid-stream | partial `<run-id>.raw.log`, session id may or may not be captured | resume by session id if captured |
| Disk full | OS error mid-write | partial logs; user investigates |

Each failure has a deterministic exit code (per [`cli-reference.md`](cli-reference.md) §"Exit codes") so chain runners can branch on cause.

## Cross-references

- [`ARCHITECTURE.md`](ARCHITECTURE.md) — component diagram and dataflow
- [`security-model.md`](security-model.md) — threat model and permission defaults
- [`validation-strategy.md`](validation-strategy.md) — how the 8 log layers double as validation
- [`tui-spec.md`](tui-spec.md) — TUI panel layout and behavior
- [`../PRD.md`](../PRD.md) — full product spec (23 sections)
- [`../DECISIONS-LOCKED.md`](../DECISIONS-LOCKED.md) — 20 locked decisions

Evidence or it didn't happen.
