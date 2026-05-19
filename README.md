# Atlas Runner

**Universal headless runtime for any Claude prompt, chain, or plan.** Point it at a prompt file or a YAML chain spec — it runs `claude -p` with the right flags, captures stream-json into 8 structured log layers, shows a live TUI, and gates between chained prompts. Two surfaces share one core: a bash CLI for shell workflows, a Python package for Claude Agent SDK composition.

```
─────────────────────────────────────────────────────────────
$ atlas-runner run prompt.md
─────────────────────────────────────────────────────────────
  model:    claude-opus-4-7
  turns:    250
  perm:     acceptEdits
  run-id:   run-20260519-143412-prompt
  log-dir:  ./logs
  ...
```

## What it is

Atlas Runner is the runtime layer for headless Claude work. The pattern was rewritten from scratch in 5+ projects before it consolidated into the in-repo scripts this product extracts and productizes. The 8 log layers, the session-id capture, the resume-on-failure semantics, the live TUI — all of it was scar tissue first, infrastructure second.

The runtime is format-agnostic. It accepts:

- A single prompt file at any path
- A declarative YAML chain spec defining N steps with gates between them
- A meta-prompt artifact (output of the `anthropic-skills:create-meta-prompts` skill)
- An Anneal plan directory (the planner output convention)
- A piped prompt or chain spec via stdin
- Direct API invocation from Python via the Claude Agent SDK

Format-specific knowledge lives in adapters. The core does not care which convention produced the chain — it runs what it's given.

## What it is not

- **Not a planner.** Anneal writes plans. Atlas Runner runs them.
- **Not a validator.** ValidationForge verifies. Atlas Runner is the runtime underneath.
- **Not a consensus engine.** Multi-Agent Consensus and Crucible cast votes. Atlas Runner is the runtime underneath.
- **Not a session miner.** It captures logs; analysis is downstream.
- **Not a prompt library.** It executes prompts; it does not provide them.
- **Not a hosted service in v1.0.** Everything is local. Hosted mode is deferred to v2.x.
- **Not "Atlas".** The Atlas agent inside the Anneal planner is a different surface — see the [Atlas vs Atlas Runner](#atlas-vs-atlas-runner) note below.

## Install

Three paths, pick the one that matches your workflow.

### pypi (Python package)

```bash
pip install atlas-runner          # core + bash CLI
pip install 'atlas-runner[tui]'   # + rich-based live TUI
```

### Claude Code plugin

```bash
claude plugin install atlas-runner@withagents
```

### From source

```bash
git clone https://github.com/krzemienski/atlas-runner.git
cd atlas-runner
pip install -e '.[tui]'
```

Full install reference and prerequisites: [`docs/INSTALL.md`](docs/INSTALL.md).

## Quick start

Run a single prompt headlessly with live TUI:

```bash
PROMPT_FILE=path/to/prompt.md atlas-runner
```

Run a 4-step chain with auto-gates between steps:

```bash
atlas-runner chain examples/chain-spec/sequential-4-step.yaml
```

Resume an interrupted session by session id:

```bash
RESUME_ID=$(cat logs/<run-id>.session) atlas-runner
```

Five-minute tour: [`docs/QUICKSTART.md`](docs/QUICKSTART.md).

## Key features

| Feature | Where it lives | Status at v0.1 |
|---|---|---|
| Generic `claude -p` driver with sane defaults | `bin/atlas-runner` | Production |
| 8-layer log fan-out (raw, jsonl, events, tools, agents, tokens, errors, debug) | `bin/atlas-runner` + `scripts/claude_viz.py` | Production |
| Live `rich`-based TUI dashboard | `scripts/claude_viz.py` | Production |
| Session id capture + one-command resume | `bin/atlas-runner` | Production |
| Bash-driven chain runner with manual gates | `examples/chain-runner/` | Production (template) |
| Six v1.0 adapters (format-agnostic input) | `src/atlas_runner/adapters/` | Skeleton — v1.0 milestone |
| Declarative YAML chain spec | `examples/chain-spec/` + `docs/chain-spec.md` | Skeleton — v0.5 milestone |
| Python API (`Runner`, `Chain`, `Step`, `Gate`, top-level `run()`) | `src/atlas_runner/` | Skeleton — v1.0 milestone |
| Claude Code plugin manifest | `.claude-plugin/` | Production (registered, runtime ships v1.0) |
| DAG executor with parallel-step support | — | Deferred to v2.0 |

## The eight log layers

Every run produces a numbered set of files under `LOG_DIR` (default `./logs/`):

| File | Contents |
|---|---|
| `<run-id>.raw.log` | Every byte `claude` emits on stdout, including `--debug` noise |
| `<run-id>.jsonl` | Stream-json events filtered to JSON lines only |
| `<run-id>.events.jsonl` | Normalized event timeline written by the TUI |
| `<run-id>.tools.csv` | One row per `tool_use` event with timestamp, name, duration, input preview |
| `<run-id>.agents.jsonl` | Subagent spawn / result / completion events |
| `<run-id>.tokens.csv` | Per-message token usage |
| `<run-id>.errors.log` | Anything that looks like an error |
| `<run-id>.debug.log` | `claude --debug` output (stderr) |
| `<run-id>.session` | Single line: the Claude session id captured from `system.init` |
| `<run-id>.summary.json` | Full run summary written by the TUI at end-of-stream |

Reference: [`docs/cli-reference.md`](docs/cli-reference.md) §"Log layers".

## Atlas vs Atlas Runner

"Atlas" is the final-plan-writer agent inside the [Anneal](https://github.com/krzemienski/anneal) planner — the agent that produces the executable plan artifact. "Atlas Runner" is this product: the runtime that runs plans Atlas writes, plus any other prompt or chain thrown at it. Two surfaces, one semantic family. The overlap is intentional. The disambiguation lives in [`docs/adr/0001-name-atlas-runner.md`](docs/adr/0001-name-atlas-runner.md) and the [glossary in the PRD](PRD.md).

## Documentation

| Doc | Read it for |
|---|---|
| [`PRD.md`](PRD.md) | Full product spec (23 sections, 103 KB) |
| [`PRD-SUMMARY.md`](PRD-SUMMARY.md) | One-pager — what + why + acceptance criteria |
| [`DECISIONS-LOCKED.md`](DECISIONS-LOCKED.md) | 20 locked decisions + 17-item follow-up registry |
| [`docs/SYSTEM-DESIGN.md`](docs/SYSTEM-DESIGN.md) | System context, scope, use cases, non-functional requirements |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Component diagram, dataflow, key design lines |
| [`docs/INSTALL.md`](docs/INSTALL.md) | Install paths, prerequisites, troubleshooting |
| [`docs/QUICKSTART.md`](docs/QUICKSTART.md) | First five minutes |
| [`docs/cli-reference.md`](docs/cli-reference.md) | Every env var, flag, exit code |
| [`docs/python-api.md`](docs/python-api.md) | `Runner`, `Chain`, `Step`, `Gate`, top-level `run()` |
| [`docs/chain-spec.md`](docs/chain-spec.md) | YAML chain-spec dialect reference |
| [`docs/adapter-interface.md`](docs/adapter-interface.md) | Adapter contract + how to write a new one |
| [`docs/tui-spec.md`](docs/tui-spec.md) | TUI panel layout + behavior |
| [`docs/security-model.md`](docs/security-model.md) | Threat model + permission defaults |
| [`docs/validation-strategy.md`](docs/validation-strategy.md) | Validation discipline (no mocks, evidence-based) |
| [`docs/troubleshooting.md`](docs/troubleshooting.md) | Common failures + recovery |
| [`docs/adr/`](docs/adr/) | Architecture Decision Records (one per locked decision) |

## Composition story

Atlas Runner sits underneath the WithAgents product family — it does not compete with them. The composition reads:

```
  Plan          →   build            →   validate          →   consensus               →   ship
  Anneal            (executor)           ValidationForge       Multi-Agent Consensus      …
  ──────────────────────────────────────────────────────────────────────────────────────────
                            Atlas Runner runs every claude -p invocation each phase needs
```

Anneal writes the plan. Atlas Runner runs the executor. ValidationForge gates each phase. Multi-Agent Consensus votes. Atlas Runner runs every `claude -p` invocation along the way. Same eight log layers. Same session resume. Same TUI when interactive.

## Status

v0.1.0 — initial extraction from the in-repo headless-runner pattern. The bash runtime is production. The Python package is a skeleton documenting the v1.0 contract. See [`CHANGELOG.md`](CHANGELOG.md) for the release plan.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). Adapter contributions are the most common path — the adapter interface is small, the registration is one entry in `src/atlas_runner/adapters/__init__.py`, and the v1.0 ship list of six built-in adapters explicitly leaves room for community-contributed ones in v1.x.

## License

MIT. See [`LICENSE`](LICENSE).

## Author

Nick Krzemienski. Part of the [WithAgents](https://withagents.dev) product family. Field notes from agentic development.

Evidence or it didn't happen.
