# Atlas Runner — Product Requirements Document

**Version:** 2.0.0-draft | **Date:** 2026-05-19 | **Author:** Nick Krzemienski
**Status:** Draft PRD for v1.0 productization of the in-repo headless-prompt-runner pattern at `../../scripts/headless/`, broadened to a universal headless runtime for any Claude prompt, chain, or plan.
**Canonical wordmark:** **Atlas Runner** (two words, TitleCase). See §7 for naming rationale and rejected candidates (Helmsman, Conduit, Steerage, Foreman, Cascade).
**Composition layer:** Atlas Runner sits *underneath* Plan → build → validate → consensus → ship as the runtime that actually executes prompts through `claude -p` in headless mode. Anneal writes the plan. Atlas Runner runs it. ValidationForge verifies it. Multi-Agent Consensus gates it. Crucible refuses to fake completion.

> **Atlas vs. Atlas Runner — disambiguation up front.** "Atlas" is the existing final-plan-writer agent inside Anneal (per `../../posts/post-19-anneal/post.md` — "final plan. Writes the executable artifact: phases, file paths, success criteria, validation gates"). "Atlas Runner" is the product that RUNS plans Atlas writes — and any other prompt or chain thrown at it. The overlap is intentional, not a collision: the agent inside Anneal is "Atlas", the product is "Atlas Runner". Two surfaces, one semantic family. Atlas writes the route; Atlas Runner drives it.

---

## 1. Executive summary

Atlas Runner is the **universal headless runtime for anything you'd otherwise hand-execute through `claude -p`.** Plans (Anneal-style). Meta-prompts (the create-meta-prompts skill output convention). Prompt chains. Single shots. Prompt DAGs. Ralph loops. Multi-agent dispatch. Atlas Runner does not care where the prompt came from or what convention the author used. It runs what it's given, with the same 8-layer log fan-out, the same live TUI, the same session-id resume, and the same inter-step gate behavior every time.

I have been running `claude -p` in headless mode for every multi-hour build for the last 8 months. Every time, the same scaffolding: 8 tee'd log layers, a stream-json parser, a live TUI dashboard, a session-id capture for one-command resume, and an inter-prompt gate so a 4-prompt chain doesn't barrel past a failed step. I rewrote this pattern from scratch for 5 projects before consolidating it at [`../../scripts/headless/`](../../scripts/headless/) — `run-claude.sh` (233 lines), `claude_viz.py` (774 lines), and `run-brand-voice-chain.sh` (275 lines). That consolidation is the v0 this PRD productizes. The brand-voice 4-prompt chain referenced throughout the original draft is **one example**, not the canonical use case.

The pattern is too useful to keep buried in one repo. Every solo agentic developer building anything non-trivial with Claude Code needs it. Every small ops team running overnight Claude jobs needs it. Every platform engineer trying to put `claude -p` into a Jenkins job needs the 8-layer log fan-out, the resume hint, and the inter-prompt gate. Every author of a prompt-convention skill (create-meta-prompts, Ralph, oh-my-claudecode autopilot, kiro, spec-kit) needs a runtime that runs *their* convention without forking the runtime. Atlas Runner packages that pattern as a Claude Code plugin, a pypi package, and a documented adapter interface so other people can install it instead of rewriting it.

Atlas Runner is **the runtime layer for headless Claude Code runs.** It runs one prompt or a chain of prompts through `claude -p`, fans out 8 structured log layers, shows a live TUI dashboard while the run is in flight, captures the session id for resume on failure, and gates between chained prompts so a failure halts the chain instead of cascading. It is not a planner, not a validator, not a consensus engine, not a prompt convention. Those are different products. Atlas Runner runs them.

### Key numbers (current v0 evidence, not v1.0 aspirational)

| Metric | Value | Source |
|---|---|---|
| Lines in `run-claude.sh` | 233 | [`../../scripts/headless/run-claude.sh`](../../scripts/headless/run-claude.sh) |
| Lines in `claude_viz.py` | 774 | [`../../scripts/headless/claude_viz.py`](../../scripts/headless/claude_viz.py) |
| Lines in `run-brand-voice-chain.sh` | 275 | [`../../scripts/headless/run-brand-voice-chain.sh`](../../scripts/headless/run-brand-voice-chain.sh) |
| Log fan-out layers per run | 8 | `run-claude.sh:84-93` (raw, jsonl, events, tools, agents, tokens, errors, debug — plus `summary.json` + `.session`) |
| Distinct stream-json event types handled | 5 | `claude_viz.py:_handle_*` (system, user, assistant, result, stream_event) |
| Projects the pattern has been copy-pasted into (callers like `run-iter-9.sh`) | 5+ | Nick's local file system; `../../run-iter-9.sh` is one in-repo example |
| Inter-prompt auto-gates in `run-brand-voice-chain.sh` | 2 | `SUMMARY.md` exists + does NOT contain "FAIL" markers (`run-brand-voice-chain.sh:135-151`) |
| Status of session-id resume hint | Working | `run-claude.sh:99-108`, `225-231` |
| Status of `--no-tui` headless mode | Working | `claude_viz.py:733-745` |

---

## 2. Problem statement

The in-repo pattern works. It is also unshippable in its current shape. Six things break when I try to apply it across projects AND across prompt conventions.

**1. Project-specific paths are hardcoded.** [`../../run-iter-9.sh`](../../run-iter-9.sh) sets `PROJECT_DIR="${PROJECT_DIR:-$HOME/Desktop/full-ui-experience-audit-iter-9}"` as a default. Every new project means rewriting the caller. The generic driver at `run-claude.sh` fixed this for me, but only inside `blog-series`. Anyone else copies the script and re-hardcodes.

**2. Python dependency is implicit.** `claude_viz.py` needs `rich`. The bash driver doesn't install it. Users get an ImportError on first run and have to know to `pip3 install --user rich`. A real product handles this.

**3. Chain orchestration is bespoke.** [`../../scripts/headless/run-brand-voice-chain.sh`](../../scripts/headless/run-brand-voice-chain.sh) is hand-rolled for the brand-voice 4-prompt chain (prompts 005 → 006 → 007 → 008). Every new chain means another bespoke wrapper script. The inter-prompt gates (`SUMMARY.md` exists, doesn't contain "FAIL") are useful but baked into one wrapper. There is no generic chain spec.

**4. No programmatic API.** Everything is shell. If I want to drive a chain from a Python orchestrator (or trigger it from a webhook, or compose with the Claude Agent SDK), I have to shell out and parse stdout. The product needs a real Python class with `run()` and `chain()` methods, plus a top-level `atlas_runner.run(prompt_or_chain)` convenience entry point.

**5. No marketplace presence.** The scripts are in `scripts/headless/`. They are not a Claude Code plugin. There is no `plugin.json`, no marketplace entry, no install command. People who would benefit from them cannot find them.

**6. Every prompt convention re-implements the same primitives.** This is the broadened scope. The in-repo pattern was rewritten for 5+ projects AND every prompt convention — `.prompts/`, ralph loops, `.planning/`, `.specs/`, ad-hoc bash, the create-meta-prompts skill output, oh-my-claudecode's autopilot loop, kiro, spec-kit — had to re-implement log fan-out, session resume, chain gating, and TUI. Atlas Runner consolidates all of them under one runtime via a documented adapter interface.

Evidence each pain is real and load-bearing:

- **Pain 1 (in-repo proof).** `run-iter-9.sh` and `run-claude.sh` exist as two separate files because the first was project-specific and the second was the cleanup. The cleanup hasn't propagated outside this repo.
- **Pain 2 (in-repo proof).** `run-claude.sh:38` says `Requires: claude (CLI), python3, rich (pip3 install --user rich)`. There is no install script.
- **Pain 3 (in-repo proof).** `run-brand-voice-chain.sh` is 275 lines of bespoke control flow for a specific 4-prompt chain. Its only generic mechanism is the `run_prompt()` function. Everything around it (Phase A vs B, the PR1 merge gate, the `SUMMARY.md` check) is brand-voice-chain-specific.
- **Pain 4 (gap-driven).** There is no Python wrapper today. The Claude Agent SDK exists and is the obvious composition target. Atlas Runner v1.0 builds the Python surface on top of the same stream-json parser that `claude_viz.py` already implements.
- **Pain 5 (gap-driven).** No Claude Code plugin currently in the published marketplace ships this exact pattern. The orchestration plugins (`oh-my-claudecode`) handle multi-agent and ralph loops, not the headless-runner concern specifically. See §9 differentiation.
- **Pain 6 (convention-driven).** Each of these conventions ships its own runner (or none at all): the create-meta-prompts skill produces an artifact but does not ship a runner, oh-my-claudecode autopilot loops are bash, Ralph loops are python or bash depending on author, `.prompts/` is convention-only with no runtime. Atlas Runner's adapter interface lets each convention ship a thin ingestion adapter instead of a full runtime.

---

## 3. Product vision and non-goals

### 3.1 Vision (one paragraph)

Atlas Runner is the universal headless runtime for Claude Code. You point it at a prompt file, a chain spec, a DAG spec, a meta-prompt artifact, a Ralph loop spec, or raw stdin. It runs `claude -p` with the right flags, captures everything that comes out of the stream-json firehose into 8 structured log layers, shows you a dense live TUI while the run is in flight, and gates between chained prompts so a failed step halts the chain. It exposes the same surface twice — a bash CLI you can drop into any project, and a Python package you can compose with the Claude Agent SDK — and a documented adapter interface so prompt-convention authors can plug in without forking the runtime. It is the layer underneath everything else WithAgents ships, and the layer underneath any other prompt-convention product that wants a real runtime.

### 3.2 What it is

- A **Claude Code plugin** installable via the marketplace
- A **Python package** installable via pypi (`pip install atlas-runner` — slug TBC)
- A **bash CLI** for shell-first workflows, ported from the existing `run-claude.sh`
- A **live TUI visualizer** built on `rich`, ported from `claude_viz.py`
- A **chain runner** that generalizes the `run-brand-voice-chain.sh` pattern
- A **stream-json parser** that handles the 5 event types Claude emits, never crashes on malformed input, and writes 6 structured log files per run (events, tools, agents, tokens, errors, summary) plus the raw/jsonl/debug tee layers
- An **adapter interface** for ingesting any prompt-convention input shape without modifying core — plugin-style adapters live at `adapters/<convention-name>.py`

### 3.3 What Atlas Runner accepts as input (the agnostic mandate)

Atlas Runner is **agnostic to any plan or meta-prompt format or workflow.** It accepts:

| Input shape | Format | Adapter | v1.0? |
|---|---|---|---|
| Single prompt file | Any path, any text format (markdown, plain text, YAML frontmatter, raw) | `raw-prompt-file` (built-in) | Yes |
| Chain spec | YAML or TOML, declarative N-step list with inter-step gates | `chain-spec` (built-in) | Yes |
| WithAgents `.prompts/` convention | `.prompts/<slug>/<slug>.md` + optional `SUMMARY.md` gate | `withagents-prompts` | Yes |
| create-meta-prompts artifact | The output convention from `create-meta-prompts` skill | `create-meta-prompts` | Yes |
| Meta-prompt single shot | A meta-prompt that produces another prompt | `meta-prompt` | Yes |
| Ralph-style self-referential loop | Loop spec with convergence criteria | `ralph-loop` | v1.x |
| oh-my-claudecode autopilot loop | OMC autopilot convention | `oh-my-claudecode-autopilot` | v1.x |
| kiro spec | kiro prompt convention | `kiro` | v1.x |
| spec-kit spec | spec-kit prompt convention | `spec-kit` | v1.x |
| DAG spec | Declarative parallel-step dependency graph | `dag-spec` | v2.0 |
| Raw stdin | Pipe arbitrary prompt text | `stdin` (built-in) | Yes |

Format detection is automatic by file extension and content sniff; an explicit `--format` flag overrides detection.

### 3.4 What it is NOT (non-goals)

| Non-goal | Why it's out of scope |
|---|---|
| **Not a general-purpose CLI runner.** Atlas Runner runs `claude -p`. It does not run arbitrary processes. | Scope discipline. The whole product is built around stream-json. Other runners are different products. |
| **Not a CI-only tool.** It works in CI (`--no-tui`) but the cockpit TUI is the default surface. | The pattern was born interactive. Operators want to watch the dashboard. CI is a mode, not the product. |
| **Not a planner.** It does not write plans. It runs the plans Anneal writes (via the `anneal` adapter). | Anneal owns plan generation. Atlas Runner is the runtime. Composition story per §8. |
| **Not a validator.** It does not write PASS/FAIL verdicts against evidence. | ValidationForge owns validation. Atlas Runner captures the logs ValidationForge would read. |
| **Not a consensus engine.** It does not spawn N independent reviewers. | Multi-Agent Consensus / Crucible own that. Atlas Runner could be used to run N parallel invocations under a consensus harness, but the harness is a different product. |
| **Not a session-mining tool.** It writes the logs the miner reads, but it does not analyze them post-hoc. | `session-insight-miner` (post-09 companion) owns post-hoc analysis. |
| **Not a prompt library.** It runs prompts; it does not curate them. | `.prompts/` per-repo conventions stay project-local. Adapters consume them. |
| **Not a prompt convention.** It is the runtime UNDER prompt conventions. | create-meta-prompts, Ralph, oh-my-claudecode autopilot, kiro, spec-kit are conventions. Atlas Runner runs them via adapters. |
| **Not a model router.** It passes `--model` through to `claude`. Routing logic stays in the caller. | Model routing is a higher-level concern. |
| **Not a worktree manager.** It does not create or manage git worktrees. | `auto-claude-worktrees` (post-06 companion) owns that. |

### 3.5 Success in one line

A solo developer can `claude plugin install atlas-runner`, then `atlas-runner run my-prompt.md` (or `atlas-runner chain chain.yaml`, or `atlas-runner --from-anneal plan-dir/`, or `atlas-runner --format meta-prompt artifact.md`), and get the same 8-layer log fan-out, live TUI, and resume-on-failure that the in-repo scripts give me today — without copy-pasting anything, and without caring which prompt convention produced the input.

---

## 4. User personas

### 4.1 Persona 1 — The solo agentic developer (primary)

**Profile.** One developer building real software with Claude Code. Runs `claude -p` overnight or for 2-hour stretches. Probably has multiple projects in flight (e.g., 5+ projects per my own typical week). Already knows the basics of stream-json, the `--max-turns` flag, and the pain of losing a 90-minute run because they pressed Ctrl-C without grabbing the session id.

**Pain.** Copies the same bash boilerplate into every project. Forgets to capture session id half the time. Has no live dashboard, so they `tail -f` the raw log and grep for tool calls. Picks up a new prompt convention (Ralph, kiro, spec-kit) and has to rewrite the runner around it.

**What Atlas Runner gives them.** `atlas-runner run prompt.md` — TUI by default, logs to `logs/`, session id captured to `logs/<run>.session`, resume hint printed on Ctrl-C. Adapters for whichever conventions they use. Two minutes to install, five minutes to integrate, zero copy-paste.

**JTBD.** "Let me run multi-hour `claude -p` jobs against any prompt convention without the bash babysitting."

### 4.2 Persona 2 — The small ops team (secondary)

**Profile.** 3–8 engineers running Claude Code as part of a content pipeline, a release-prep automation, or a nightly refactor sweep. They want a shared way to launch and monitor headless runs without each engineer reinventing the scaffolding. They probably run runs on a shared box (a Mac mini, a small VPS) and SSH in to check status.

**Pain.** Runs fail at 2am. Nobody knows which log file holds the failure. The session id is gone because the trap on Ctrl-C never fired (process was OOM-killed). The chain ran step 3 even though step 2's `SUMMARY.md` said FAIL. Engineers are using three different prompt conventions on the same team and each has a different runner.

**What Atlas Runner gives them.** Generic chain runner with auto-gates. A `atlas-runner status` command that lists in-flight runs from a shared log directory. `--no-tui` mode that writes the same logs without a terminal. A consistent `summary.json` per run that the team can ingest into Datadog / Honeycomb / a Sheet. One runtime under all of the team's prompt conventions.

**JTBD.** "Standardize how our team runs headless Claude across all our automation, regardless of which prompt format each engineer prefers."

### 4.3 Persona 3 — The enterprise platform engineer (tertiary)

**Profile.** A platform engineer at a 50+ developer org evaluating Claude Code for internal automation. Reports to a director who wants SOC2-friendly audit trails. Cares about reproducibility, log retention, and air-gapped operation. Will not install random scripts off GitHub.

**Pain.** No standardized way to run `claude -p` with audit logging. No artifact that proves what a Claude run did. No story for resume after a transient failure. Internal teams have splintered into 4 different homegrown runners.

**What Atlas Runner gives them.** A plugin with a documented manifest, a Python package with type hints and an MIT license, structured logs in CSV + JSONL that drop into existing log pipelines, a `--permission-mode` default that errs on the side of explicit user approval, a `summary.json` per run that doubles as an audit record, and a single runtime that supports whichever prompt conventions internal teams have already adopted.

**JTBD.** "Give me a Claude-headless-runner I can defend in a security review and standardize across our internal teams."

### 4.4 Persona 4 — The prompt-convention author (NEW in v2)

**Profile.** Author / maintainer of a prompt convention (Ralph loops, create-meta-prompts, oh-my-claudecode autopilot, kiro, spec-kit, or a homegrown internal convention). Has shipped the convention's *shape* but doesn't want to also ship a runtime.

**Pain.** Re-implementing the same primitives (log fan-out, TUI, session resume, gates) for their convention. Users ask "how do I actually run this?" and the answer is a bash one-liner that does not feel like a product.

**What Atlas Runner gives them.** A documented adapter interface. Their convention becomes `atlas-runner --format <convention> <input>`. They contribute an adapter (a small Python module under `adapters/`), and their users get the same cockpit Atlas Runner gives everyone else.

**JTBD.** "Let me ship my prompt convention without re-implementing a runtime."

---

## 5. Core features

Features are graded MUST-HAVE for v1.0, SHOULD-HAVE for v1.0, NICE-TO-HAVE deferred to v1.x.

### 5.1 MUST-HAVE (v1.0)

The MUST-HAVE list is restructured around the agnostic input model. Format-agnostic ingestion is the headline, not a footnote.

| ID | Feature | Description | Evidence / Source |
|---|---|---|---|
| MH-01 | **Multiple input formats** | Atlas Runner accepts: single prompt file, chain spec (YAML/TOML), DAG spec (v2.0), meta-prompt artifact, Ralph loop spec (v1.x), raw stdin. v1.0 ships the first three plus stdin. | NEW — broadens the original §5 |
| MH-02 | **Format detection + explicit format flag** | `--format prompt \| chain \| dag \| meta-prompt \| ralph \| stdin` overrides auto-detection (by extension + content sniff). | NEW |
| MH-03 | **Adapter interface** | Plugin-style adapters at `adapters/<convention>.py` ingest convention-specific shapes. v1.0 ships: `raw-prompt-file`, `chain-spec`, `withagents-prompts`, `create-meta-prompts`, `stdin`. Adapters can be installed later as auxiliary packages. | NEW |
| MH-04 | **Pluggable output handlers** | TUI, JSON, plain text, structured log fan-out — selectable per-run via `--output-handler tui \| json \| plain \| logs-only`. | NEW |
| MH-05 | **Single-prompt headless run** | `atlas-runner run <prompt-file>` invokes `claude -p` with sane defaults and tees output to 8 log layers. Prompt file can live anywhere — no folder-structure requirement. | Ported from `run-claude.sh:111-196` |
| MH-06 | **Stream-json parser** | Parses 5 event types (system, user, assistant, result, stream_event). Never crashes on malformed input. Writes per-event normalized record to `events.jsonl`. | Ported from `claude_viz.py:_handle_*` methods |
| MH-07 | **Live TUI dashboard** | `rich`-based TUI with turn progress, tool counts, recent tool calls, subagent activity, token usage, errors, and recent assistant text. | Ported from `claude_viz.py:render_layout` (lines 556-670) |
| MH-08 | **`--no-tui` mode** | Same parsing, same logs, no terminal output. For CI / cron / SSH-detached runs. | Ported from `claude_viz.py:733-745` |
| MH-09 | **Session id capture + resume** | Capture `session_id` from `system.init` event to `<run>.session` file. Print resume command on Ctrl-C / SIGTERM / SIGHUP. | `run-claude.sh:99-108`, `225-231`; `claude_viz.py:704-707` |
| MH-10 | **8-layer log fan-out** | Per run, write: `.raw.log`, `.jsonl`, `.events.jsonl`, `.tools.csv`, `.agents.jsonl`, `.tokens.csv`, `.errors.log`, `.debug.log` — plus `.summary.json` and `.session`. | `run-claude.sh:84-93` + `claude_viz.py:LogWriters` |
| MH-11 | **Chain spec format** | YAML or TOML file declaring an ordered list of steps. Each step: prompt path, max-turns, optional gates. | NEW — generalizes `run-brand-voice-chain.sh` |
| MH-12 | **Inter-step auto-gates** | After each step, evaluate gates declaratively (e.g., "file exists", "file does not contain regex"). Halt chain on failure. | Generalized from `run-brand-voice-chain.sh:135-151` |
| MH-13 | **Bash CLI surface** | `atlas-runner run`, `atlas-runner chain`, `atlas-runner resume`, `atlas-runner status` — installable via the plugin or via `pip install atlas-runner` (slug TBC). | NEW |
| MH-14 | **Python API surface** | `atlas_runner.Runner(...).run()`, `atlas_runner.Chain(...).run()`, plus top-level `atlas_runner.run(prompt_or_chain)` — async-friendly, returns a typed result. Integrates with the Claude Agent SDK as a peer surface to the shell adapter. | NEW |
| MH-15 | **Plugin manifest** | `.claude-plugin/plugin.json` + `.claude-plugin/marketplace.json` registering `/atlas-runner:run` and `/atlas-runner:chain` slash commands. | NEW |
| MH-16 | **Permission-mode discipline** | Default `--permission-mode acceptEdits`. Document `bypassPermissions` as opt-in with a security warning. Never default to bypass. | Inherits from `run-claude.sh:48`; v1.0 hardens the doc |
| MH-17 | **Run summary** | At EOF (or on signal), write `<run>.summary.json` with totals: turns, tool calls by name, token usage, cost, error count, agent count, duration. | `claude_viz.py:LogWriters.write_summary` |
| MH-18 | **Resume by run-id** | `atlas-runner resume <run-id>` reads `<run>.session` and re-invokes with `--resume`. | Ported from `run-claude.sh:130-131` + new CLI verb |
| MH-19 | **Pre-flight checks** | Before invoking `claude`, verify: `claude` CLI in PATH, `jq` in PATH (if shell mode), `rich` installed (if Python mode), prompt file exists. Print actionable errors. | `run-claude.sh:60-78` |

### 5.2 SHOULD-HAVE (v1.0)

| ID | Feature | Description |
|---|---|---|
| SH-01 | **Parallel chain mode** | Chain spec supports `parallel: true` per step group — run N prompts concurrently, merge logs by run-id. |
| SH-02 | **Resume across chains** | `atlas-runner chain resume <chain-run-id>` picks up at the first non-PASS step. |
| SH-03 | **Log rotation** | Optional max-size on `.raw.log` with rotation to `.raw.log.1`, `.raw.log.2`, etc. |
| SH-04 | **Cost budget guard** | `--max-cost-usd 5.00` halts the run when `total_cost_usd` from the result event crosses the budget. |
| SH-05 | **mac niceties as opt-in** | `osascript` notification + `say` on completion, gated behind `--notify`. Default off (current `run-claude.sh:215-222` defaults ON unless `QUIET_MAC=1`). |
| SH-06 | **Redaction layer** | Optional regex list applied to log writes — replace matches with `***REDACTED***`. For secrets that leak into tool inputs. |
| SH-07 | **HTML summary report** | `atlas-runner report <run-id>` generates a self-contained HTML view of the run from the structured logs. |
| SH-08 | **Telemetry opt-in** | Local-only telemetry by default. Opt-in to send anonymized run counts to a hosted endpoint. Off by default. |
| SH-09 | **Anneal adapter first-class invocation** | `atlas-runner --from-anneal <plan-dir>` is a first-class CLI shape; the `anneal` adapter understands Anneal's plan output structure. |

### 5.3 NICE-TO-HAVE (deferred to v1.x and v2.0)

| ID | Feature | Notes |
|---|---|---|
| NH-01 | **Ralph loop adapter** | `--format ralph` ingests a Ralph-style self-referential loop spec. v1.x. |
| NH-02 | **oh-my-claudecode autopilot adapter** | `--format oh-my-claudecode-autopilot` ingests OMC's autopilot loop convention. v1.x. |
| NH-03 | **kiro adapter** | `--format kiro` for the kiro prompt convention. v1.x. |
| NH-04 | **spec-kit adapter** | `--format spec-kit` for the spec-kit prompt convention. v1.x. |
| NH-05 | **DAG executor** | `--format dag` ingests a parallel-step dependency graph. v2.0. |
| NH-06 | **Web dashboard** | A small `atlas-runner serve` that exposes the same TUI over HTTP for headless boxes. Out of v1.0 scope. |
| NH-07 | **Multi-run aggregator** | `atlas-runner aggregate logs/` produces a cross-run report. Belongs in `session-insight-miner` (post-09 companion). |
| NH-08 | **Slack / Discord webhooks** | Run-complete pings. Defer until v1.1 — webhook secrets handling is a real surface to design. |
| NH-09 | **Plugin hot-reload** | Reload the chain spec mid-run if it changes on disk. Probably a footgun. Defer. |
| NH-10 | **GUI launcher** | A small Tauri / Electron wrapper. Out of scope; the TUI is the cockpit. |

---

## 6. Architecture

### 6.1 Components

The architecture is restructured around the adapter interface. The **core** is format-agnostic: it speaks to adapters, not to specific prompt file shapes. Adapters are the surface where convention-specific knowledge lives. The Python Agent SDK integration is a **peer** to the shell adapter, not a child of it.

```
┌──────────────────────────────────────────────────────────────────┐
│  USER ENTRY POINTS                                               │
│                                                                  │
│  bash CLI                Python API              Claude Code     │
│  atlas-runner run …      atlas_runner.run(…)    /atlas-runner:run│
│  atlas-runner chain …    Runner(…) / Chain(…)   /atlas-runner:   │
│  atlas-runner --from-…   atlas_runner.events()    chain          │
└────────┬────────────────────────┬─────────────────────┬─────────┘
         │                        │                     │
         └────────────────────────┼─────────────────────┘
                                  ▼
┌──────────────────────────────────────────────────────────────────┐
│  ADAPTERS (format-specific ingestion)                            │
│                                                                  │
│  raw-prompt-file       chain-spec           withagents-prompts   │
│  create-meta-prompts   stdin                anneal (SH-09)       │
│  ralph-loop (v1.x)     oh-my-claudecode-autopilot (v1.x)         │
│  kiro (v1.x)           spec-kit (v1.x)      dag-spec (v2.0)      │
│                                                                  │
│  Each adapter exposes: load() → IR, gates() → list[Gate]         │
└────────┬─────────────────────────────────────────────────────────┘
         │ normalized intermediate representation (IR)
         ▼
┌──────────────────────────────────────────────────────────────────┐
│  CORE (atlas_runner.core) — format-agnostic                      │
│                                                                  │
│  Runner          → invokes `claude -p` with stream-json          │
│  ChainRunner     → orchestrates Step[] with gates                │
│  StreamProcessor → parses stream-json (5 event types)            │
│  LogWriters      → writes 8 log layers + summary.json            │
│  GateEvaluator   → evaluates declarative gates between steps     │
│  ResumeManager   → captures + replays session id                 │
└────────┬─────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────────┐
│  OUTPUT HANDLERS (pluggable, selectable per-run)                 │
│                                                                  │
│  TUI (rich)      → live dashboard (default)                      │
│  Quiet (--no-tui)→ periodic stderr stats only                    │
│  JSON            → events as JSON to stdout for piping           │
│  Plain           → human-readable stream to stdout               │
│  Logs-only       → write logs, no console output                 │
│  Report (HTML)   → post-hoc report from logs (SH-07)             │
└──────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌──────────────────────────────────────────────────────────────────┐
│  LOG ARTIFACTS (per run, under <log-dir>/<run-id>.*)             │
│                                                                  │
│  .raw.log       — everything claude emits on stdout              │
│  .jsonl         — filtered JSON-only audit trail                 │
│  .events.jsonl  — normalized + timestamped events                │
│  .tools.csv     — every tool_use with timing + previews          │
│  .agents.jsonl  — every subagent spawn / result                  │
│  .tokens.csv    — per-turn usage + cumulative                    │
│  .errors.log    — anything error-shaped                          │
│  .debug.log     — claude --debug stderr                          │
│  .summary.json  — EOF aggregate (turns, tools, agents, cost)     │
│  .session       — session_id captured from system.init           │
└──────────────────────────────────────────────────────────────────┘
```

Key architectural invariants:

- **The core does not know what a `.prompts/` directory is.** That knowledge lives in the `withagents-prompts` adapter. The core sees a normalized IR (a list of `Step` objects with optional `Gate` lists).
- **The Python Agent SDK integration is a peer surface.** It calls into `atlas_runner.core` directly via the Python API; it does not wrap the shell adapter.
- **Adapters can be installed independently.** v1.0 bundles five built-in adapters inside the plugin/package. v1.x adapters can be installed as auxiliary packages (`pip install atlas-runner-adapter-ralph`).

### 6.2 Dataflow (single run)

The dataflow mirrors `run-claude.sh:189-196` exactly. The only changes for v1.0 are (a) everything below the `claude` invocation is owned by a single Python process instead of a bash pipeline with `tee`/`grep`/`jq`/`python3`, and (b) the input is routed through an adapter before reaching the core.

```
                    ┌─────────────────────────┐
                    │  USER INPUT (any shape) │
                    │  prompt file / chain    │
                    │  YAML / DAG / meta-prompt│
                    │  / stdin / Anneal output │
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │      ADAPTER            │
                    │  load() → IR            │
                    │  gates() → list[Gate]   │
                    └────────────┬────────────┘
                                 │ normalized IR
                                 ▼
                    ┌─────────────────────────┐
                    │   claude -p             │
                    │   --output-format       │
                    │   stream-json           │
                    └──────────┬──────────────┘
                               │ stdout (JSON lines + noise)
                               │ stderr (--debug output)
                               ▼
                    ┌─────────────────────────┐
                    │   StreamProcessor       │
                    │   - JSON parse          │
                    │   - dispatch by         │
                    │     event type          │
                    │   - update state        │
                    └──────────┬──────────────┘
                               │
             ┌─────────────────┼─────────────────┐
             ▼                 ▼                 ▼
     ┌────────────┐    ┌────────────┐    ┌────────────┐
     │  Output    │    │ LogWriters │    │ ResumeMgr  │
     │  Handler   │    │ (8 layers) │    │ (session   │
     │  (TUI/etc) │    │            │    │  capture)  │
     └────────────┘    └────────────┘    └────────────┘
```

### 6.3 Dataflow (chain)

```
chain-spec.yaml (or DAG spec, or Anneal plan dir)
    │
    ▼
┌────────────────┐  adapter loads to normalized IR
│   ADAPTER      │
└──────┬─────────┘
       │ Step[]
       ▼
┌────────────────┐    pass: continue
│  Step 1: run   │───┐
└──────┬─────────┘   │
       │             ▼
       │      ┌──────────────┐    fail: halt + emit chain-summary
       └─────▶│ GateEvaluator│──────────────────────────────────▶ exit non-zero
              │ (declarative)│
              └──────┬───────┘
                     │ pass
                     ▼
              ┌────────────────┐
              │  Step 2: run   │
              └──────┬─────────┘
                     │
                     ▼
                    ...
```

### 6.4 Two distribution surfaces

Atlas Runner ships as both a Claude Code plugin AND a Python package. The two surfaces share the same `atlas_runner.core` library — neither is a wrapper of the other.

| Surface | Install | Primary user | Entry points |
|---|---|---|---|
| Claude Code plugin | `claude plugin install atlas-runner@<marketplace>` | Solo developer using Claude Code | `/atlas-runner:run`, `/atlas-runner:chain` slash commands; bundled `atlas-runner` CLI on PATH |
| Python package | `pip install atlas-runner` (slug TBC) | Anyone composing with the Agent SDK, anyone scripting outside Claude Code | `from atlas_runner import Runner, Chain, run`; `python -m atlas_runner run …` |

The plugin manifest declares the bash/Python commands as a single set of skills. The pypi package is the same code, with the plugin manifest excluded.

### 6.5 Stream-json event handling (full table)

From `claude_viz.py:307-320` plus extensions for v1.0. Atlas Runner handles every documented event type and explicitly logs unknown types to `events.jsonl` without crashing.

| Event type | Subtype | Handler responsibility |
|---|---|---|
| `system` | `init` | Capture `session_id`, `model`, `cwd`, `permissionMode`. Persist `session_id` to `.session` file immediately. |
| `assistant` | — | Increment `turn_count`. Walk `message.content[]`. For each `tool_use`, record a new ToolCall. For each `text`, push to recent-assistant ring buffer. For each `thinking`, skip (privacy + volume). Record usage delta to `.tokens.csv`. |
| `user` | — | Walk `message.content[]`. For each `tool_result`, look up the originating ToolCall, write to `.tools.csv` with `duration_ms` and result preview. Mark agent lifecycle if applicable. |
| `result` | `success` / `error_max_turns` / etc. | Capture `total_cost_usd`. Mark error subtypes to `.errors.log`. |
| `stream_event` | — | Partial deltas — log to `.events.jsonl` only, do not surface to TUI (noise). |
| (unknown) | — | Log to `.events.jsonl` as `unknown:<type>`. Never crash. |

### 6.6 Configuration sources (precedence high → low)

1. CLI flags (`--model`, `--max-turns`, `--permission-mode`, `--log-dir`, `--no-tui`, `--format`, `--output-handler`)
2. Env vars (matching the existing `run-claude.sh` env-var contract: `PROJECT_DIR`, `MODEL`, `MAX_TURNS`, `PERMISSION_MODE`, `LOG_DIR`, `NO_TUI`, `RESUME_ID`, `ADD_DIRS`, `MCP_TIMEOUT`)
3. Project-local config (`./.atlas-runner.toml`)
4. User-global config (`~/.atlas-runner/config.toml`)
5. Built-in defaults (model: `claude-opus-4-7`, max-turns: 250, permission-mode: `acceptEdits`)

---

## 7. Naming

The canonical name is **Atlas Runner.** The original draft picked Helmsman; this section is preserved (with its rejected-candidates list) and rewritten around the Atlas Runner choice.

### 7.1 Candidates considered (and rejected)

| Name | Status | Why rejected |
|---|---|---|
| **Atlas Runner** | **Selected (canonical)** | Extends the existing "Atlas" semantic from Anneal (final-plan-writer agent) — Atlas writes the route, Atlas Runner drives it. Two-word TitleCase wordmark fits the catalog. pypi slug `atlas-runner` is more likely available than generic single-word candidates. |
| Helmsman | Rejected | Cockpit metaphor is strong but the single-word generic is almost certainly taken on pypi, and "Helmsman" does not connect to any existing WithAgents semantic. |
| Conduit | Rejected | Passive metaphor; reads as a pass-through layer, but Atlas Runner is active (gates, halts, retries). Namespace risk. |
| Steerage | Rejected | Self-deprecating edge fits the brand, but archaic and discovery-unfriendly. |
| Foreman | Rejected | Reads as a job title, not a tool. Construction metaphor is off-family. |
| Cascade | Rejected | Already used elsewhere (Cursor feature). Namespace collision. |
| Pilot | Rejected | Trademark collision risk with GitHub Copilot adjacency. Too short for discovery. |

### 7.2 Recommendation: **Atlas Runner**

Three reasons.

**1. The Atlas semantic already exists in the WithAgents universe.** Per `../../posts/post-19-anneal/post.md`, Atlas is Anneal's final-plan-writer agent: *"final plan. Writes the executable artifact: phases, file paths, success criteria, validation gates."* Atlas Runner extends that semantic — it RUNS the plans Atlas writes, plus any other plan, prompt, chain, DAG, or meta-prompt thrown at it. The product wordmark inherits the gravity of the existing agent name. Atlas writes; Atlas Runner runs. This is overlap-by-design, not a collision.

**2. The two-word wordmark differentiates the agent from the product.** "Atlas" stays the agent inside Anneal. "Atlas Runner" is the product. Anyone reading both names together gets the relationship without any prose: the agent writes, the runner runs. The surfaces are distinct (one is an internal agent role inside one plugin, the other is a top-level product with its own plugin + pypi + catalog entry).

**3. pypi slug availability is more probable.** `helmsman` is almost certainly taken (generic single word, common metaphor). `atlas-runner` is specific enough to have a real chance. Fallback slugs are documented in §14.

### 7.3 Disambiguation block (canonical — copy into README, docs site, catalog entry)

> **Atlas** (the agent) — the final-plan-writer role inside the Anneal plugin. Lives at `posts/post-19-anneal/post.md` and inside the Anneal plugin's agent roster. Atlas takes Hephaestus's draft and writes the executable artifact: phases, file paths, success criteria, validation gates.
>
> **Atlas Runner** (the product) — the universal headless runtime for Claude prompts, chains, and plans. Lives as its own plugin + pypi package + (eventually) standalone repo. Atlas Runner runs the plans Atlas writes, and any other prompt or chain thrown at it.
>
> The overlap is intentional. Atlas writes the route. Atlas Runner drives it.

If `atlas-runner` is taken on pypi, fallback order: `atlas-runner-cli` → `wa-atlas-runner` → `atlas-prompt-runner`. Reject single-word `atlas` (collision with the agent name).

---

## 8. Composition story — where Atlas Runner fits

Per brand `§4.3`, every WithAgents product positions itself via the composition story: `Plan → build → validate → consensus → ship`, evidence at every step.

Atlas Runner is the **runtime** that sits underneath every one of those phases — and underneath any prompt-convention product (create-meta-prompts, Ralph, oh-my-claudecode autopilot, kiro, spec-kit) that wants a real runtime instead of bespoke bash.

```
              ┌──────────────────────────────────────────────┐
              │             USER INTENT                      │
              │  "Run the thing. Evidence at every step."    │
              └──────────────────┬───────────────────────────┘
                                 │
                                 ▼
   ┌─────────┐    ┌─────────┐   ┌──────────────┐   ┌──────────┐   ┌─────┐
   │  Plan   │───▶│  Build  │──▶│   Validate   │──▶│Consensus │──▶│Ship │
   │ Anneal  │    │ (Ralph- │   │ValidationFge │   │ Crucible │   │ (PR)│
   │         │    │  like)  │   │              │   │   MAC    │   │     │
   └────┬────┘    └────┬────┘   └──────┬───────┘   └────┬─────┘   └──┬──┘
        │              │               │                │             │
        │              │               │                │             │
        ▼              ▼               ▼                ▼             ▼
   ╔══════════════════════════════════════════════════════════════════╗
   ║                       ATLAS RUNNER                               ║
   ║          The runtime that actually executes each phase.          ║
   ║   Same 8 log layers, same TUI, same gates, same resume hint.     ║
   ║                                                                  ║
   ║   Anneal's plan? Atlas Runner runs the prompts that built it     ║
   ║      (via the anneal adapter — SH-09).                           ║
   ║   ValidationForge's journeys? Atlas Runner runs the validation   ║
   ║      prompts that capture evidence.                              ║
   ║   Crucible's three reviewers? Atlas Runner runs the three        ║
   ║      reviewer invocations in parallel (SH-01).                   ║
   ║   The build itself? Atlas Runner runs the build prompt.          ║
   ║   create-meta-prompts artifact? Atlas Runner runs it via the     ║
   ║      create-meta-prompts adapter.                                ║
   ║   Ralph loop / OMC autopilot / kiro / spec-kit? Via adapters.    ║
   ╚══════════════════════════════════════════════════════════════════╝
```

### 8.1 Per-phase use of Atlas Runner

| Phase | What Atlas Runner runs | Adapter | Chain spec? |
|---|---|---|---|
| **Plan** (Anneal) | The 9 agent prompts (Metis → Prometheus → Momus → Red-Team Trinity → Oracle → Hephaestus → Atlas) | `anneal` | Yes — 9-step chain with auto-gates between phases |
| **Build** (Ralph-style loops) | The implementation prompt, looped under a `atlas-runner chain --loop` mode | `ralph-loop` (v1.x) | Yes — single-step chain with loop directive |
| **Validate** (ValidationForge) | The platform-detect prompt, then per-journey validation prompts | `chain-spec` | Yes — fanout chain |
| **Consensus** (Crucible / Multi-Agent Consensus) | Three reviewer prompts spawned in parallel | `chain-spec` | Yes — parallel-step chain (SH-01) |
| **Ship** | Optional final prompt that opens the PR via `gh` | `raw-prompt-file` | Yes — single-step chain |

### 8.2 What Atlas Runner does NOT replace

Atlas Runner is the runtime. It does not replace the products above. The product chain still does its work:

- Anneal writes the plan
- ValidationForge writes the journey list and the verdict
- Crucible decides PASS/FAIL on the consensus gate
- The PR is opened by `gh`, not by Atlas Runner

Atlas Runner is the bash/Python plumbing that lets each of those products invoke `claude -p` without rewriting the same 233 + 774 + 275 lines of scaffolding.

### 8.3 Relationship to prompt-convention products

Atlas Runner is **NOT a competitor** to prompt-convention products. It is the runtime layer underneath any of them.

| Prompt convention | Owner | Atlas Runner relationship |
|---|---|---|
| `.prompts/` (WithAgents-internal) | This repo / Nick | `withagents-prompts` adapter ingests the convention |
| create-meta-prompts | Anthropic skills catalog | `create-meta-prompts` adapter ingests meta-prompt artifacts |
| Ralph loops | post-08 (`ralph-loop-patterns`) | `ralph-loop` adapter (v1.x) ingests the loop spec |
| oh-my-claudecode autopilot | OMC plugin | `oh-my-claudecode-autopilot` adapter (v1.x) |
| kiro | external | `kiro` adapter (v1.x) |
| spec-kit | external | `spec-kit` adapter (v1.x) |
| Hand-written markdown | anyone | `raw-prompt-file` (built-in) |

The repo-local `.prompts/` convention (see `../../.prompts/005-voice-gates-current-edits-do/005-voice-gates-current-edits-do.md` and `../../.prompts/007-v1.2-comprehensive-sweep-plan/007-v1.2-comprehensive-sweep-plan.md`) is **one** human-readable surface for the chains Atlas Runner runs. The `withagents-prompts` adapter consumes it. Other adapters consume other conventions.

---

## 9. Differentiation

The differentiation table is broadened from the v1 draft. Atlas Runner is differentiated against three classes of comparable products: manual scripts, prompt-convention products, and adjacent runtimes.

### 9.1 Vs. manual scripts and adjacent runtimes

| Capability | Manual `claude -p` scripts | Ralph loops (post-08) | OMC autopilot | Aider headless mode | Atlas Runner v1.0 |
|---|:---:|:---:|:---:|:---:|:---:|
| Single-prompt headless run | yes (DIY) | partial (loops) | yes | yes | **yes (built-in)** |
| Chain of prompts with auto-gates | no | partial (loop, not chain) | partial | no | **yes (declarative spec)** |
| Format-agnostic input (adapters) | no | no | no | no | **yes (5 built-in, more in v1.x)** |
| Live TUI dashboard | no | no | partial (status only) | minimal | **yes (rich, 6-panel)** |
| 8-layer log fan-out | no | no | no | partial (1 layer) | **yes (raw/jsonl/events/tools/agents/tokens/errors/debug)** |
| Session id resume | manual (grep) | no | partial | no | **yes (one command)** |
| Plugin manifest | no | partial | yes | no (CLI only) | **yes (.claude-plugin)** |
| Python API for Agent SDK composition | no | no | no | no (Aider's own SDK) | **yes (`from atlas_runner import Runner, run`)** |
| Permission-mode discipline | per-script | per-script | per-loop | n/a | **defaults to `acceptEdits`** |
| Cost budget guard | no | no | no | no | **SH-04 (v1.0 should-have)** |
| Generic across projects | no (bespoke) | per-loop | yes | yes | **yes** |

### 9.2 Vs. prompt-convention products (Atlas Runner is the runtime layer, not a competitor)

Atlas Runner does NOT compete with prompt-convention products. It is the runtime underneath any of them.

| Prompt-convention product | What it owns | What Atlas Runner adds |
|---|---|---|
| create-meta-prompts (skill) | Generates meta-prompt artifacts | Runs them — `--format meta-prompt` |
| Ralph loops (post-08) | Iterative self-referential loop pattern | Runs the loop with 8-layer logs + TUI |
| oh-my-claudecode autopilot | Higher-level orchestration | Runs the prompts the autopilot dispatches |
| kiro | External prompt convention | `kiro` adapter (v1.x) |
| spec-kit | External prompt convention | `spec-kit` adapter (v1.x) |

The composition rule: prompt conventions define **what** a workflow looks like. Atlas Runner defines **how** the workflow runs. Each prompt convention can ship a thin adapter and inherit the runtime instead of re-implementing it.

### 9.3 Differentiation summary

- **Vs. manual `claude -p` scripts:** Atlas Runner is what every solo developer is reimplementing in their `run-*.sh` files. The pattern is well-known. The packaging is not.
- **Vs. Ralph loops (post-08):** Ralph loops are about iterative *retry* of a single prompt until convergence. Atlas Runner is about *sequential or parallel chaining* of distinct prompts with gates, plus the runtime substrate for any prompt convention. The two compose: a Ralph loop runs inside an Atlas Runner step (via the `ralph-loop` adapter in v1.x).
- **Vs. OMC autopilot:** OMC is a higher-level orchestrator. Its autopilot loops sit one layer up from Atlas Runner. OMC could call Atlas Runner to actually execute a prompt; today it shells out to `claude` directly. Integration is a v1.x adapter story.
- **Vs. Aider headless mode:** Aider is a different product entirely (not Claude Code; not stream-json). It is the closest comparable in terms of "headless AI coder runtime," but it doesn't speak Claude Code's plugin / skill / agent vocabulary and it can't run a chain of Claude Code prompts. Different ecosystem.
- **Vs. WithAgents Plan/Validate/Consensus products:** Atlas Runner is the runtime, not a replacement. The composition story (§8) is the canonical answer.
- **Vs. prompt-convention products:** Atlas Runner runs whatever shape they produce, via adapters. Not a competitor — the runtime layer underneath.

### 9.4 Why Atlas Runner is not a feature inside another product

Two reasons.

**Reason 1: the runtime is reusable across all the WithAgents products AND across all prompt conventions.** If the 8-layer log fan-out and the chain runner lived inside ValidationForge, Anneal would have to reinvent them — or worse, ValidationForge would have to be a dependency of Anneal. Pulling the runtime out as its own product means every WithAgents product can depend on Atlas Runner without depending on each other. The same logic extends to prompt conventions: create-meta-prompts, Ralph, and kiro can all ship adapters instead of forking the runtime.

**Reason 2: a lot of users want the runtime without the rest of the stack.** A solo developer running an overnight `claude -p` job doesn't need Anneal's red-team or ValidationForge's evidence pipeline. They need the cockpit, the logs, and the resume hint. Atlas Runner is shippable to that user as a standalone product.

---

## 10. API surface (shell)

The bash CLI is the primary surface for solo developers. Compatibility with the existing `run-claude.sh` env-var contract is preserved so anyone moving from the in-repo scripts can switch with minimal friction. The CLI command is `atlas-runner` (full form). A short alias `atlas` is intentionally NOT introduced — that name belongs to the agent inside Anneal.

### 10.1 Commands

| Command | Purpose | Exit codes |
|---|---|---|
| `atlas-runner run <prompt-file>` | Run a single prompt headless (any format) | 0 success, 1 prompt error, 2 preflight failure, 3 budget exceeded, 130 SIGINT |
| `atlas-runner chain <chain-spec.yaml>` | Run a declared chain with gates | 0 all-PASS, 1 step failure, 2 preflight failure, 4 gate failure |
| `atlas-runner resume <run-id>` | Re-invoke with `--resume <session-id>` from `<run-id>.session` | (inherits from `run`) |
| `atlas-runner status [<log-dir>]` | List in-flight and recent runs from a log directory | 0 always |
| `atlas-runner report <run-id>` | (SH-07) Generate HTML report from logs | 0 success, 5 missing logs |
| `atlas-runner --from-anneal <plan-dir>` | (SH-09) First-class Anneal-plan ingestion | (inherits from `chain`) |

### 10.2 Flags (`atlas-runner run`)

| Flag | Default | Description |
|---|---|---|
| `--format` | auto (detect by extension + content sniff) | One of `prompt`, `chain`, `dag`, `meta-prompt`, `ralph`, `stdin`. Selects the adapter. |
| `--output-handler` | `tui` | One of `tui`, `json`, `plain`, `logs-only`. Selects the output handler. |
| `--model` | `claude-opus-4-7` | Passes through to `claude --model` |
| `--max-turns` | `250` | Passes through to `claude --max-turns` |
| `--permission-mode` | `acceptEdits` | One of `acceptEdits` / `bypassPermissions` / `default` / `plan`. `bypassPermissions` requires explicit `--i-know` confirm flag. |
| `--log-dir` | `./logs` | Where to write the 8 log layers |
| `--run-id` | `run-YYYYMMDD-HHMMSS[-label]` | Prefix for log files |
| `--run-label` | (empty) | Human label appended to run-id |
| `--project-dir` | `$PWD` | Working directory for the `claude` invocation |
| `--add-dir` | (empty, repeatable) | Extra `--add-dir` paths |
| `--no-tui` | `false` | Skip TUI, emit periodic stderr stats (equivalent to `--output-handler logs-only` with stderr ticks) |
| `--mcp-timeout-ms` | `600000` | Passes through to `MCP_TIMEOUT` env |
| `--resume` | (none) | Resume a session by id |
| `--max-cost-usd` | (none, SH-04) | Halt when `total_cost_usd` crosses budget |
| `--redact-pattern` | (none, repeatable, SH-06) | Regex applied to log writes |
| `--notify` | `false` (was ON in `run-claude.sh`) | mac notification + `say` on completion |

### 10.3 Env var compatibility

For drop-in compatibility with the existing in-repo scripts, the env vars from `run-claude.sh:43-57` are honored as a fallback (CLI flags take precedence):

```
PROJECT_DIR, PROMPT_FILE, MODEL, MAX_TURNS, PERMISSION_MODE,
RUN_ID, RUN_LABEL, LOG_DIR, ADD_DIRS, RESUME_ID,
NO_TUI, QUIET_MAC, MCP_TIMEOUT
```

### 10.4 Expected stdout (banner)

```
=== atlas-runner run ===
  project:      /Users/nick/Desktop/blog-series
  model:        claude-opus-4-7
  turns:        250
  perm:         acceptEdits
  format:       prompt (auto-detected)
  adapter:      raw-prompt-file
  run-id:       run-20260519-143012
  log-dir:      /Users/nick/Desktop/blog-series/logs
  prompt:       .prompts/005-voice-gates-current-edits-do/005.md
  mcp-tmo:      600000ms

  raw:          logs/run-20260519-143012.raw.log
  jsonl:        logs/run-20260519-143012.jsonl
  events:       logs/run-20260519-143012.events.jsonl
  tools:        logs/run-20260519-143012.tools.csv
  agents:       logs/run-20260519-143012.agents.jsonl
  tokens:       logs/run-20260519-143012.tokens.csv
  errors:       logs/run-20260519-143012.errors.log
  summary:      logs/run-20260519-143012.summary.json
  session:      logs/run-20260519-143012.session
  debug:        logs/run-20260519-143012.debug.log

[TUI takes over]
```

### 10.5 Chain spec format (YAML, MH-11)

```yaml
# chain.yaml
chain: brand-voice-v1.2-phase-a
project_dir: /Users/nick/Desktop/blog-series
defaults:
  model: claude-opus-4-7
  permission_mode: acceptEdits

steps:
  - id: voice-gates-current-edits
    prompt: .prompts/005-voice-gates-current-edits-do/005-voice-gates-current-edits-do.md
    max_turns: 120
    gates:
      - kind: file_exists
        path: .prompts/005-voice-gates-current-edits-do/SUMMARY.md
      - kind: file_does_not_match
        path: .prompts/005-voice-gates-current-edits-do/SUMMARY.md
        pattern: '^\*\*[0-9]+ of [0-9]+ files? FAIL'

  - id: pr-draft
    prompt: .prompts/006-pr-draft-do/006-pr-draft-do.md
    max_turns: 80
    gates:
      - kind: file_exists
        path: .prompts/006-pr-draft-do/SUMMARY.md
```

The brand-voice example is **one example** of the chain spec, not the canonical use case. Any prompt convention can express its workflow as a chain spec (or ship an adapter that emits one).

The two gate kinds shown here (`file_exists`, `file_does_not_match`) generalize the two gates in `run-brand-voice-chain.sh:135-151`. Additional gate kinds for v1.0: `exit_code_zero` (the run itself succeeded) and `summary_field_equals` (e.g., `summary.json:turn_count > 0`).

### 10.6 DAG spec format (v2.0 preview)

DAG specs are deferred to v2.0 but the shape is documented here so v1.0 chain specs can grow into them:

```yaml
# dag.yaml (v2.0)
dag: validation-fanout
nodes:
  - id: detect
    prompt: prompts/detect.md
  - id: web-validator
    prompt: prompts/web.md
    depends_on: [detect]
  - id: api-validator
    prompt: prompts/api.md
    depends_on: [detect]
  - id: verdict
    prompt: prompts/verdict.md
    depends_on: [web-validator, api-validator]
```

---

## 11. API surface (Python)

The Python package is the composition surface for the Claude Agent SDK and for any caller that wants programmatic control. The classes mirror the bash CLI verbs. The Python Agent SDK integration is a **peer** to the shell adapter, not a child of it — the SDK calls into `atlas_runner.core` directly.

### 11.1 Class shape

```python
# atlas_runner/__init__.py
from .core import Runner, Chain, Step, Gate, RunResult, ChainResult
from .core import run  # top-level convenience

# atlas_runner/core.py
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Literal, AsyncIterator, Union

PermissionMode = Literal["acceptEdits", "bypassPermissions", "default", "plan"]
GateKind = Literal["file_exists", "file_does_not_match",
                   "exit_code_zero", "summary_field_equals"]
InputFormat = Literal["prompt", "chain", "dag", "meta-prompt",
                      "ralph", "stdin"]


@dataclass
class Gate:
    kind: GateKind
    path: Optional[Path] = None
    pattern: Optional[str] = None
    field: Optional[str] = None
    value: Optional[str] = None


@dataclass
class Step:
    id: str
    prompt: Path
    max_turns: int = 250
    model: str = "claude-opus-4-7"
    permission_mode: PermissionMode = "acceptEdits"
    gates: list[Gate] = None


@dataclass
class RunResult:
    run_id: str
    exit_code: int
    session_id: Optional[str]
    summary: dict  # parsed summary.json
    log_dir: Path


@dataclass
class ChainResult:
    chain_id: str
    steps_passed: int
    steps_total: int
    halted_at: Optional[str]  # step id where it halted, or None
    step_results: list[RunResult]


class Runner:
    def __init__(
        self,
        prompt: Path | str,
        *,
        project_dir: Path = None,
        model: str = "claude-opus-4-7",
        max_turns: int = 250,
        permission_mode: PermissionMode = "acceptEdits",
        log_dir: Path = None,
        run_id: str = None,
        no_tui: bool = False,
        max_cost_usd: float = None,
        format: InputFormat = None,  # auto-detect if None
    ) -> None: ...

    def run(self) -> RunResult:
        """Synchronous run. Blocks until completion."""

    async def run_async(self) -> RunResult:
        """Async run for Agent SDK composition."""

    async def events(self) -> AsyncIterator[dict]:
        """Yield parsed stream-json events as they arrive."""


class Chain:
    def __init__(
        self,
        steps: list[Step],
        *,
        project_dir: Path = None,
        log_dir: Path = None,
        chain_id: str = None,
        on_gate_fail: Literal["halt", "continue"] = "halt",
    ) -> None: ...

    def run(self) -> ChainResult: ...
    async def run_async(self) -> ChainResult: ...

    @classmethod
    def from_yaml(cls, path: Path) -> "Chain": ...

    @classmethod
    def from_anneal(cls, plan_dir: Path) -> "Chain": ...


def run(
    prompt_or_chain: Union[Path, str, dict],
    *,
    format: InputFormat = None,
    **kwargs,
) -> Union[RunResult, ChainResult]:
    """Top-level convenience entry point for Agent SDK composition.
    Dispatches to Runner or Chain based on format + content shape."""
```

### 11.2 Usage examples

**Single run (sync):**

```python
from pathlib import Path
from atlas_runner import Runner

result = Runner(
    prompt=Path(".prompts/005-voice-gates-current-edits-do/005.md"),
    max_turns=120,
).run()

print(result.run_id, result.exit_code, result.session_id)
print(result.summary["turn_count"], result.summary["cumulative_cost_usd"])
```

**Top-level convenience (Agent SDK composition):**

```python
from atlas_runner import run

# Single prompt
result = run("path/to/prompt.md")

# Chain from YAML
result = run("path/to/chain.yaml", format="chain")

# Anneal plan directory
result = run("plans/260519-feature/", format="chain")  # uses anneal adapter
```

**Chain from YAML:**

```python
from atlas_runner import Chain

chain = Chain.from_yaml(Path("chain.yaml"))
result = chain.run()

if result.halted_at:
    print(f"Halted at step {result.halted_at}")
```

**Async, streaming events (Agent SDK composition):**

```python
import asyncio
from atlas_runner import Runner

async def watch():
    runner = Runner(prompt="prompt.md", no_tui=True)
    async for event in runner.events():
        if event["type"] == "assistant":
            # do something with each assistant turn
            ...

asyncio.run(watch())
```

### 11.3 Claude Agent SDK integration

The Claude Agent SDK (Python, Anthropic's official) exposes `query()` and `ClaudeSDKClient` for in-process agent runs. Atlas Runner is complementary: it wraps the `claude` CLI (out-of-process), which is what most multi-hour real-codebase work uses today. v1.0 ships Atlas Runner as a standalone Python package with the top-level `atlas_runner.run()` convenience entry point so a Python program can call `atlas_runner.run(prompt_or_chain)` and get back a typed result without thinking about adapters. v1.1 adds an explicit `atlas_runner.sdk.AtlasAgent` shim that routes Agent-SDK-style calls through Atlas Runner's runtime so users get the same logs / TUI / gates whether they use the SDK or the CLI.

---

## 12. TUI specification

The TUI is the cockpit. It exists to let an operator monitor a long-running headless job at a glance. Per brand `§1.5`, it is "Cockpit, not poster" — dense, utilitarian, traffic-light status pills, no decoration.

### 12.1 Six panels (current `claude_viz.py:render_layout`)

```
┌──────────────────────────────────────────────────────────────────┐
│ HEADER                                                           │
│ run-id: run-20260519-143012   session: 8a3b9c…   model: opus-4-7 │
│                                                  elapsed: 124.3s │
├──────────────────────────────────────────────────────────────────┤
│ PROGRESS                                                         │
│ turn ████████████░░░░░░  43/250  •  tool_calls=187  •  errors=2  │
├──────────────────────┬───────────────────────────────────────────┤
│ TOOL COUNTS (top 12) │ RECENT TOOL CALLS (latest 8)              │
│ Read           87    │ ok    Read         42ms  posts/post-19…  │
│ Edit           54    │ ok    Edit         18ms  → patch=15      │
│ Bash           21    │ ok    Bash       1240ms  pnpm build      │
│ Glob           14    │ err   WebFetch    934ms  404 not found   │
│ Grep            8    │ ok    Grep         12ms  pattern="^@\\b" │
│ Task            3    │ run   Task            —  spawn agent     │
├──────────────────────┼───────────────────────────────────────────┤
│ SUBAGENTS (3)        │ TOKEN USAGE (cumulative)                  │
│ done    researcher   │ input              42,318                 │
│ done    planner      │ output             18,902                 │
│ run     reviewer     │ cache_read      1,094,432                 │
│                      │ cache_creation     12,084                 │
│                      │ cost (USD)        $0.3742                 │
├──────────────────────┴───────────────────────────────────────────┤
│ ERRORS (2)             │ LAST ASSISTANT TEXT (5)                 │
│ tool_error:WebFetch:…  │ Reading posts/post-19/post.md to find…  │
│ result:error_max_turns │ The frontmatter says series_total: 33…  │
│                        │ I'll apply the locked-decision-#3 fix…  │
└──────────────────────────────────────────────────────────────────┘
```

### 12.2 Status colors (brand-locked per `brand-voice-guidelines.md §5.2`)

| State | Color | Use |
|---|---|---|
| PASS / ok | `#34D08C` (status-pass) | tool result success, subagent completed |
| FAIL / error | `#FF3D52` (status-fail) | tool result error, errors panel |
| WARN / running | `#FFB84D` (status-warn) | tool in flight, subagent in flight |
| INFO | `#5EE6F2` (status-info) | metadata (run-id, session-id) |

These map onto `rich` named colors at render time. The TUI is a terminal surface, so the four colors are the closest ANSI/truecolor approximations. The brand contract is that PASS is always green, FAIL is always crimson — that holds in the TUI.

### 12.3 Refresh and density

- Default refresh: 4 Hz (configurable via `--refresh-hz`)
- Density: 6 panels, ~25–30 rows total, fits in a 100×40 terminal comfortably; degrades gracefully to 80×24
- Scrollback preserved: `Live(screen=False)` per `claude_viz.py:727` — the TUI updates inline, does not take over the terminal

### 12.4 Headless mode (`--no-tui`)

Same parsing, no TUI. Emits one line to stderr every 5 seconds:

```
[atlas-runner] line=4218 turn=43 tools=187 agents=3 errors=2
```

Final line on EOF:

```
[atlas-runner] DONE run_id=run-… turns=43/250 tools=187 agents=3 errors=2 cost=$0.3742
[atlas-runner] summary: logs/run-….summary.json
```

---

## 13. Plugin manifest

The plugin manifest follows the Claude Code plugin format. Atlas Runner registers two slash commands, no skills (it's a runtime, not a methodology), no hooks (it doesn't enforce gates against user code), and a bundled bash CLI. Adapters are SUB-MODULES inside the plugin (under `adapters/`) OR can be installed as their own auxiliary packages later (`atlas-runner-adapter-ralph`, etc.).

### 13.1 `.claude-plugin/plugin.json`

```json
{
  "name": "atlas-runner",
  "displayName": "Atlas Runner",
  "description": "Universal headless runtime for any Claude prompt, chain, or plan. Format-agnostic, 8 log layers, live TUI, session resume.",
  "version": "1.0.0",
  "author": {
    "name": "Nick Krzemienski"
  },
  "homepage": "https://withagents.dev/products/atlas-runner",
  "repository": {
    "type": "git",
    "url": "https://github.com/krzemienski/atlas-runner.git"
  },
  "keywords": [
    "headless",
    "claude-p",
    "stream-json",
    "tui",
    "chain-runner",
    "dag-runner",
    "meta-prompt",
    "session-resume",
    "adapter-interface"
  ],
  "commands": "./commands/",
  "skills": "./skills/",
  "bin": {
    "atlas-runner": "./bin/atlas-runner"
  }
}
```

### 13.2 `.claude-plugin/marketplace.json`

```json
{
  "marketplace_id": "withagents",
  "category": "runtime",
  "subdomain": "atlas-runner.withagents.dev",
  "tier": 2,
  "accent": {
    "token": "--atlas-runner-accent",
    "hex": "#TBD-see-§19-Q7"
  },
  "tagline_short": "Universal headless runtime for Claude.",
  "preview_status": true
}
```

### 13.3 Slash commands

| Command | Maps to | Notes |
|---|---|---|
| `/atlas-runner:run` | `atlas-runner run` bash CLI | Accepts a prompt file path, a chain spec, or pipes stdin; auto-detects format |
| `/atlas-runner:chain` | `atlas-runner chain` bash CLI | Accepts a YAML chain spec path |

### 13.4 Skills (minimal)

Atlas Runner is a runtime, not a methodology. v1.0 ships exactly two skills, both thin: `atlas-runner-run` (documents the run command + flags + adapter interface) and `atlas-runner-chain` (documents the chain spec format). The skills exist so the Claude Code plugin surface area is non-empty and the slash commands have referenceable instructions. They are not methodology skills like ValidationForge's 40-skill catalog.

### 13.5 Adapters (bundled vs. auxiliary)

| Adapter | Status in v1.0 | Distribution |
|---|---|---|
| `raw-prompt-file` | Built-in | Bundled in plugin/package |
| `chain-spec` | Built-in | Bundled |
| `withagents-prompts` | Built-in | Bundled |
| `create-meta-prompts` | Built-in | Bundled |
| `stdin` | Built-in | Bundled |
| `anneal` (SH-09) | Built-in (v1.0 should-have) | Bundled |
| `ralph-loop` | Deferred to v1.x | Auxiliary package: `atlas-runner-adapter-ralph` |
| `oh-my-claudecode-autopilot` | Deferred to v1.x | Auxiliary package |
| `kiro` | Deferred to v1.x | Auxiliary package |
| `spec-kit` | Deferred to v1.x | Auxiliary package |
| `dag-spec` | Deferred to v2.0 | Bundled when shipped |

---

## 14. Distribution

### 14.1 Channels

| Channel | Status | Priority |
|---|---|---|
| Claude Code plugin marketplace (Anthropic + community lists) | v1.0 launch | P0 |
| pypi (`pip install atlas-runner`, slug TBC) | v1.0 launch | P0 |
| GitHub repo (public, MIT) — `https://github.com/krzemienski/atlas-runner` (slug TBC) | v1.0 launch | P0 |
| `withagents.dev/products/atlas-runner` catalog stub | v1.0 launch | P0 |
| `atlas-runner.withagents.dev` Tier-2 hyper-landing | v1.0 launch if PST contract met; otherwise v1.1 | P1 |
| Homebrew tap (`brew install krzemienski/tap/atlas-runner`) | v1.x | P2 |
| npm wrapper (for users who don't want to install Python) | v1.x | P2 |

### 14.2 The 4-rule product gate

Atlas Runner must meet the 4-rule product gate from `../../docs/product-topology.md §1`:

| Rule | Atlas Runner compliance |
|---|---|
| **Installable** | Yes — Claude Code plugin AND pypi package AND clone-and-run bash |
| **Public** | Yes — repo will be public (`https://github.com/krzemienski/atlas-runner`, slug TBC) |
| **Standalone** | Yes — runs without Nick's machine. Only dependencies are `claude` CLI, `python3 >= 3.9`, `rich`, `jq` (in shell mode) |
| **Use case articulable** | Yes — "Headless runtime for any Claude prompt, chain, or plan." |

The schema row in `products.ts`:

```typescript
{
  id: "atlas-runner",
  title: "Atlas Runner",
  tagline: "Universal headless runtime for Claude.",
  repoUrl: "https://github.com/krzemienski/atlas-runner",
  kind: "plugin",
  status: "preview",  // until v1.0 launch
  seriesPost: <TBD — see §19 Q3>,
}
```

### 14.3 PST contract for `withagents.dev/products/atlas-runner`

Per the Product Site Template in `../../CLAUDE.md`:

| PST section | Atlas Runner content |
|---|---|
| Hero | "Universal headless runtime for Claude." + 25–45 word subhead |
| What it does (3 sentences) | (S1) "Atlas Runner runs one prompt or a chain of prompts through `claude -p` in headless mode, regardless of which prompt convention produced the input." (S2) "It fans out 8 log layers, shows a live TUI, gates between chained steps so a failure halts the chain, and accepts adapters for any prompt-convention input shape." (S3) "It is the runtime layer under every other WithAgents product — Anneal plans, Atlas Runner runs, ValidationForge verifies." |
| Quick-start usage (≥2 inline examples) | `atlas-runner run prompt.md` + `atlas-runner chain chain.yaml` |
| Visual explainer | The §6.1 component diagram + the §8 composition story diagram |
| How it works | Numbered list of phases per §6.2 |
| Feature matrix | The MH-01..19 table |
| Install | `claude plugin install atlas-runner` OR `pip install atlas-runner` |
| Docs | Linked from hyper-landing or `/products/atlas-runner` |
| Changelog | `CHANGELOG.md` in repo |
| Links | GitHub · post-NN · catalog stub · brand site |

### 14.4 Repo extraction milestone (NEW in v2)

Atlas Runner is **future infrastructure** that will eventually live as its own repo with its own remote. The development path:

1. **Initial development (v0.1 → v1.0):** Atlas Runner lives at `tools/atlas-runner/` inside `blog-series/`, or as a direct extraction from `scripts/headless/`. This keeps the velocity high during early development — same repo as the v0 it's extracted from.

2. **Pre-extraction (v1.0 release):** Atlas Runner is feature-complete inside `blog-series/`. The plugin manifest validates. The pypi package builds. The validation gate (per ValidationForge `/validate`) passes.

3. **Extraction cutover (v1.1):** Atlas Runner moves to its own repo at `github.com/krzemienski/atlas-runner` (slug TBC). The pypi package publishes under `atlas-runner` (or fallback slug). The catalog entry in `products.ts` points to the new repo. The in-repo copy at `blog-series/tools/atlas-runner/` is replaced with a stub or removed.

Per `../../docs/canonical-topology.md §5c` orphan rule: once Atlas Runner is its own product with its own repo, it does not live at `blog-series/` root — it lives as a peer of the other companion repos (multi-agent-consensus, anneal, etc.).

Extraction cutover criteria:

- All v1.0 acceptance criteria PASS (AC-01 through AC-28)
- Plugin marketplace listing is in a stable state (approved or accepted as preview)
- pypi slug is reserved
- `withagents.dev/products/atlas-runner` is live and meets PST contract
- At least one external user (non-Nick) has installed Atlas Runner from the marketplace or pypi

---

## 15. Telemetry and privacy

Per the brand contract and the security persona (§4.3), telemetry is **off by default** and local-only by default.

| Layer | What Atlas Runner captures | Where it stays |
|---|---|---|
| Per-run logs (8 layers) | Everything Claude emits + parsed events | Local `<log-dir>`. Never sent anywhere. |
| `summary.json` | Aggregate counts, cost, duration | Local. Never sent. |
| `.session` file | The `session_id` string | Local. Never sent. |
| Opt-in telemetry (SH-08) | Anonymized run counts, version, exit codes | Sent only if user runs `atlas-runner telemetry on`. Endpoint TBD. |
| Crash reports | None auto-collected | If user opens a GitHub issue they can attach logs voluntarily |

The `--debug.log` file may contain prompt text and tool inputs. Users who run Atlas Runner against sensitive prompts should be aware that `claude --debug` prints those by design. The `--redact-pattern` flag (SH-06) covers the most common cases (API keys, JWTs).

---

## 16. Security model

### 16.1 Permission mode defaults

The current `run-claude.sh:48` defaults to `acceptEdits`. Atlas Runner v1.0 keeps that default. The four modes:

| Mode | Default? | Behavior | Security note |
|---|---|---|---|
| `acceptEdits` | yes | Auto-accepts file edits, prompts on dangerous operations | Reasonable default for solo dev workflows |
| `bypassPermissions` | no | No prompts, all operations auto-approved | Requires explicit `--i-know` flag to enable. Documented as dangerous. |
| `default` | no | Standard interactive mode | Pointless for headless — defeats the purpose |
| `plan` | no | No write operations | Useful for read-only chains; flagged in chain spec |

### 16.2 Secret handling

- Env vars containing secrets (`ANTHROPIC_API_KEY`, etc.) are inherited by the `claude` subprocess. Atlas Runner does not log them.
- The `--redact-pattern` flag (SH-06) applies a regex list to log writes. The default redaction list (planned for v1.0): `Bearer [A-Za-z0-9._-]+`, `sk-ant-[A-Za-z0-9-]+`, `Basic [A-Za-z0-9+/=]+`.
- Prompt files are read from disk as-is. If a prompt file contains a secret, it is the user's responsibility to keep that out of logs.

### 16.3 Log permissions

- Log directory created with `mode 0700` (owner-only) by default
- Individual log files inherit umask
- `atlas-runner` does not chown or chgrp anything

### 16.4 Subprocess hardening

- `claude` is invoked via `subprocess.Popen` (Python) or directly (bash) with no shell expansion of user-supplied paths
- The chain spec is parsed via a YAML safe-loader — no arbitrary code execution from spec files
- Gate evaluation uses Python's `re` module on file contents — no shell exec
- Adapters are Python modules under `adapters/`; only adapters bundled with the plugin/package or installed as auxiliary packages from pypi are loaded. No dynamic loading from chain spec paths.

---

## 17. Acceptance criteria for v1.0

Validation-first per the ValidationForge Iron Rules in `../../.claude/CLAUDE.md`. Every criterion below is testable against a real running system. No mocks, no fake metrics. Anything marked `[ACCEPTANCE TARGET]` is a measurement to be taken at v1.0 release, not a current claim.

### 17.1 Functional acceptance (must all PASS)

| ID | Criterion | How to validate |
|---|---|---|
| AC-01 | `atlas-runner run prompt.md` produces all 8 log files plus `.summary.json` and `.session`, none empty | List `<log-dir>/<run-id>.*` after a real run; check sizes |
| AC-02 | `.session` file contains a valid Claude session id | Pattern match `[a-f0-9-]{36}` |
| AC-03 | `atlas-runner resume <run-id>` re-invokes successfully against the captured session | Run, Ctrl-C, resume; observe `--resume` flag passed |
| AC-04 | TUI renders all 6 panels in a 100×40 terminal | Visual inspection via `visual-inspection` skill |
| AC-05 | `--no-tui` mode emits stderr stats every ~5s without crashing | Tail stderr during a real run |
| AC-06 | `atlas-runner chain chain.yaml` halts at the first failed gate | Construct a chain whose step 2 fails its gate; observe halt |
| AC-07 | `atlas-runner chain chain.yaml --on-gate-fail continue` runs all steps regardless | Same chain; observe step 3 still runs |
| AC-08 | Python `Runner(...).run()` returns a `RunResult` with non-empty `session_id` and `summary` | Real invocation in a test repo |
| AC-09 | `Chain.from_yaml(...).run()` runs a 4-step chain matching `run-brand-voice-chain.sh` semantics | Use a real 4-step spec |
| AC-10 | Plugin installs cleanly via `claude plugin install` and registers `/atlas-runner:run` + `/atlas-runner:chain` | Fresh Claude Code session |
| AC-11 | `pip install atlas-runner` works on python3.9, 3.10, 3.11, 3.12, 3.13 | CI matrix |
| AC-12 | Stream parser does not crash on malformed JSON line | Inject malformed line; assert `parse_error` event written to `.events.jsonl` |
| AC-13 | All 5 documented stream-json event types are dispatched correctly | Inject each event type; verify handler ran |
| AC-14 | `--max-cost-usd 0.01` halts a real run when cost crosses the budget | Real invocation against a long prompt |
| AC-15 | `--permission-mode bypassPermissions` requires `--i-know` flag | Run without flag; expect non-zero exit + error message |

### 17.2 Agnostic input model acceptance (NEW in v2)

| ID | Criterion | How to validate |
|---|---|---|
| AC-25 | Runs a prompt file from any path with no `.prompts/`-style folder structure required | Place a single `.md` file in an arbitrary tmpdir; `atlas-runner run /tmp/foo.md` succeeds |
| AC-26 | Runs a YAML chain spec with N steps and inter-step gates | Author a 5-step chain; observe gates evaluated between every step |
| AC-27 | Adapter interface accepts a new adapter registered as a Python entry point | Author a stub adapter; install as auxiliary package; `--format <stub>` loads it |
| AC-28 | Integrates with the Claude Agent SDK so a Python program can call `atlas_runner.run(prompt_or_chain)` and get back a typed result | Real Python invocation; assert `RunResult` or `ChainResult` returned |

Note: AC-29 ("DAG spec where two prompts run in parallel and a third depends on both") is deferred to v2.0 acceptance and is NOT a v1.0 gate.

### 17.3 Performance acceptance

| ID | Criterion | Target |
|---|---|---|
| AC-16 | TUI frame rate stays at the configured refresh rate (default 4 Hz) under a 500-tool-call run | `[ACCEPTANCE TARGET — measure in v1.0]` |
| AC-17 | Stream parser keeps up with a real `claude -p` firehose without falling behind | `[ACCEPTANCE TARGET — measure in v1.0]` |
| AC-18 | Log file write overhead < 5% of run wall time | `[ACCEPTANCE TARGET — measure in v1.0]` |
| AC-19 | Cold start (`atlas-runner run` invocation → first event handled) < 2 seconds | `[ACCEPTANCE TARGET — measure in v1.0]` |

### 17.4 Documentation acceptance

| ID | Criterion |
|---|---|
| AC-20 | `README.md` includes Quick Start, Commands, Layout, Adapters, and Composition sections per brand `§9` |
| AC-21 | `CHANGELOG.md` exists and starts at v1.0.0 |
| AC-22 | `withagents.dev/products/atlas-runner` catalog stub meets PST contract (§14.3) |
| AC-23 | Every CLI flag in §10.2 is documented in `--help` and in `README.md` |
| AC-24 | Composition story per §8 appears in the README first 500 words, including the Atlas vs. Atlas Runner disambiguation block |

### 17.5 Validation gate

v1.0 ships only if AC-01 through AC-28 all PASS against a real Claude Code session, with evidence captured per ValidationForge Iron Rule 3 ("never mark a journey PASS without specific cited evidence"). The validation plan is run via ValidationForge's `/validate` pipeline against the Atlas Runner repo.

---

## 18. Milestones

No real dates. Work-back from a hypothetical "shippable in 10 weeks" budget, with explicit milestones for the repo-extraction cutover.

| Week | Milestone | Exit criteria |
|---|---|---|
| 1 | **v0.1 — Scaffold inside `blog-series/`** | `tools/atlas-runner/` directory created. `plugin.json` and `pyproject.toml` committed. CI matrix configured (in-repo). License (MIT) added. Feature parity with current `scripts/headless/` achieved (`atlas-runner run` produces the same 8-layer logs as `run-claude.sh`). |
| 2 | **v0.2 — Core port + adapter interface** | `atlas_runner/core.py` ports the stream parser from `claude_viz.py:StreamProcessor`. Adapter interface defined (`adapters/<name>.py` with `load()` / `gates()`). First two adapters (`raw-prompt-file`, `stdin`) work. |
| 3 | **v0.3 — TUI + logs** | TUI renders all 6 panels. 8 log layers written. AC-01, AC-04, AC-12, AC-13 PASS. |
| 4 | **v0.4 — Bash CLI + plugin manifest** | `atlas-runner run` works end-to-end. AC-02, AC-03, AC-05, AC-15 PASS. Plugin manifest loads in fresh Claude Code session (AC-10). |
| 5 | **v0.5 — Chain spec + gates + first convention adapter** | Chain spec format defined and validated. `atlas-runner chain` runs the existing `run-brand-voice-chain.sh` workflow as a chain spec. First convention adapter (`withagents-prompts`) implemented. AC-06, AC-07, AC-09, AC-26 PASS. |
| 6 | **v0.6 — More adapters + Python API** | `create-meta-prompts` and `anneal` adapters implemented. `Runner`, `Chain`, `Step`, `Gate`, `RunResult`, `ChainResult`, top-level `run()` all stable. AC-08, AC-25, AC-28 PASS. `atlas_runner.events()` async generator works. |
| 7 | **v0.7 — Should-haves + hardening** | SH-04 (cost budget), SH-06 (redaction), SH-08 (telemetry off). AC-14 PASS. |
| 8 | **v1.0 — In-repo release candidate** | 3+ adapters bundled, TUI feature-complete, plugin manifest validated. All v1.0 acceptance criteria (AC-01..AC-28) PASS via ValidationForge `/validate`. PST catalog stub deployed at `withagents.dev/products/atlas-runner`. Launch post drafted. |
| 9 | **v1.1 — REPO EXTRACTION CUTOVER** | Extracted to `github.com/krzemienski/atlas-runner` (slug TBC). pypi package published. WithAgents products catalog updated. `tools/atlas-runner/` in `blog-series/` either removed or replaced with stub. |
| 10 | **Launch week** | GitHub repo flips public. Plugin marketplace listing submitted. Catalog entry live. Launch post + X thread + LinkedIn article + newsletter excerpt go out. |

### 18.1 v2.0 milestones (post-launch)

| Milestone | Scope |
|---|---|
| v1.1.x patch series | Bug fixes from launch-week feedback |
| v1.2 | `ralph-loop` adapter, `oh-my-claudecode-autopilot` adapter |
| v1.3 | `kiro` adapter, `spec-kit` adapter, Slack/Discord webhooks (NH-08) |
| v2.0 | DAG executor (`dag-spec` adapter), parallel-step support as first-class chain spec feature, web dashboard (NH-06) |

---

## 19. Open questions

<open_questions>
<confidence>medium</confidence>
<dependencies>name confirmation, pypi slug availability, subdomain, post slot in series, tier, adapter ship list for v1.0, chain spec format inheritance, DAG executor packaging, Anneal integration shape</dependencies>
<assumptions>
- The Claude Code plugin marketplace accepts plugins whose primary surface is a bundled bash CLI
- pypi has an unused slug for `atlas-runner` or one of the alternates
- `withagents.dev/products/atlas-runner` and `atlas-runner.withagents.dev` are available (no current conflict in product-topology.md §2 list)
- The "Atlas" agent in Anneal and the "Atlas Runner" product can coexist semantically without users confusing the two surfaces
</assumptions>

- **Q1.** Final name confirmation. **Atlas Runner** is canonical (§7). Rejected candidates: Helmsman, Conduit, Steerage, Foreman, Cascade. If a stakeholder objects to the overlap with the existing Atlas agent, the override path is to edit §7 + §13 + the product slug everywhere it appears.
- **Q2.** pypi slug. `atlas-runner` is more likely available than the original `helmsman` candidate but is not guaranteed. Fallback order: `atlas-runner-cli` → `wa-atlas-runner` → `atlas-prompt-runner`. Pick one before v1.0.
- **Q3.** Post slot in the series. The brand-voice doc and the series memory show 19+ posts already with no fixed total. Does Atlas Runner get a dedicated post (post-NN where NN is the next free slot), or does it surface inside an existing infrastructure-themed post (e.g., post-17 / post-18 SDK vs CLI)? Recommendation: dedicated post, since the product story (universal runtime underneath the entire stack and underneath any prompt convention) is too load-bearing to fold into another post.
- **Q4.** Tier. Tier-1 (apex route only) or Tier-2 (subdomain)? Per the tier ladder in `../../CLAUDE.md`, Tier-2 requires docs > 15 pages OR distinct brand OR nested doc tree. Atlas Runner likely has < 15 pages of docs at v1.0. Recommendation: launch at **Tier-1** (`withagents.dev/products/atlas-runner`), promote to Tier-2 if docs grow (adapter docs alone could push past 15 pages).
- **Q5.** Should Atlas Runner ship a built-in Ralph-loop mode (SH-01 expanded into a `--loop` directive) in v1.0, or stay adapter-only? Ralph loops are a different pattern (retry until convergence). They compose well with Atlas Runner but they are not Atlas Runner's primary job. Recommendation: adapter-only in v1.0 (deferred to v1.x); first-class loop directive considered for v2.0.
- **Q6.** Should the chain spec be YAML or TOML? YAML is more familiar for chain orchestration (CI configs are YAML). TOML is more lossless and is already in `pyproject.toml`. Recommendation: **YAML** for the chain spec, TOML for the user-global config (`~/.atlas-runner/config.toml`).
- **Q7.** Per-product accent for Atlas Runner. Per `../../docs/product-topology.md §6`, every Tier-2 product owns an accent. If Atlas Runner launches at Tier-1, the catalog stub stays crimson-locked. If/when it gets a subdomain, it needs a sanctioned accent. Candidates: deep teal (`#0ea5b7`-ish, fits the "control surface" feel), graphite (`#4b5563`, the cockpit panel look). Defer until tier promotion.
- **Q8.** Does Atlas Runner v1.0 ship with built-in support for OMC's autopilot loop or stay scope-clean? OMC is the closest neighbor (orchestration layer). Recommendation: stay scope-clean for v1.0. Integration is a v1.x story; an OMC-side adapter is more honest than baking OMC awareness into Atlas Runner core.
- **Q9.** What happens if Anthropic ships a native headless-runner CLI flag that overlaps with Atlas Runner's value? Mitigation: Atlas Runner's value is the 8-log fan-out + TUI + chain runner + adapter interface, not the `claude -p` wrapper. Even if `claude -p` gains a built-in chain runner, the TUI + structured logs + Python API + adapter ecosystem still differentiate.
- **Q10.** Should v1.0 ship a hosted version (`atlas-runner serve`) or stay local-only? Recommendation: **local-only for v1.0.** Hosted is a v1.x story and lives in a separate plane (multi-tenancy, auth, etc.).
- **Q11.** License. MIT is the default for the WithAgents product family. Confirm before launch.
- **Q12.** Release cadence post-v1.0. SemVer; minor releases on a 4–6 week cadence; patch releases as-needed. Confirm before launch.
- **Q13.** Which prompt-convention adapters ship in v1.0 vs deferred to v1.x? Recommended v1.0 list: `raw-prompt-file`, `chain-spec`, `withagents-prompts`, `create-meta-prompts`, `stdin`, `anneal` (SH-09). Deferred to v1.x: `ralph-loop`, `oh-my-claudecode-autopilot`, `kiro`, `spec-kit`. Stakeholder may want to bump or drop any of these.
- **Q14.** Does the chain spec format inherit from any existing YAML chain definition standard (GitHub Actions workflow YAML, Tekton, Argo, Drone, GitLab CI), or is it Atlas-Runner-native? Recommendation: **Atlas-Runner-native**, intentionally minimal. Existing standards drag in too much CI-pipeline-specific surface (services, runners, environments) that doesn't fit a Claude prompt chain.
- **Q15.** Should the DAG executor (v2.0) be a separate package or stay in the core? Recommendation: stay in core. Parallel-step is a natural extension of the Step list, not a separate concern.
- **Q16.** How does Atlas Runner relate to Anneal's plan output specifically? Is `atlas-runner --from-anneal <plan-dir>` a first-class invocation (SH-09)? Recommendation: yes — the Anneal-to-Atlas-Runner handoff is the canonical integration in the WithAgents stack, and Anneal's plan output is structured enough to deserve direct ingestion via a dedicated adapter rather than requiring users to hand-write a chain spec.
- **Q17.** Repo extraction timing. v1.1 in §18 puts the extraction at week 9. Is that the right cutover point, or should the repo extraction happen at v1.0 launch directly? Recommendation: v1.0 in-repo for development velocity, v1.1 extraction once the API is stable. Open to stakeholder override.
</open_questions>

---

## 20. Risks and mitigations

### 20.1 Technical risks

| Risk | Probability | Impact | Mitigation |
|---|:-:|:-:|---|
| Stream-json format changes in a Claude CLI release | medium | high | The parser already tolerates unknown event types (`claude_viz.py:359`). Regression tests run against captured stream-json fixtures from multiple CLI versions. |
| `rich` API churn breaks the TUI | low | medium | Pin `rich` minor version. The TUI is ~115 lines (`render_layout`); rewriting against another library if needed is bounded. |
| `claude` CLI removes `--debug` or `--include-partial-messages` | low | medium | Both flags are documented and load-bearing for the current pattern. If removed, the 8-layer logs degrade gracefully — `debug.log` would be empty, `stream_event` rows would not appear. The other 7 layers still work. |
| Long runs OOM on the parser side (large `events.jsonl` ring buffer) | medium | medium | The ring buffers (`tool_recent`, `agent_recent`, `errors`, `last_assistant_text`) are already bounded via `deque(maxlen=…)`. State that accumulates (`tool_counts`, `agents` dict) is bounded by the run's tool-call count, not by run length. `[ACCEPTANCE TARGET — measure peak RSS in v1.0]`. |
| Python 3.9 compatibility for `dataclass` defaults / type unions | low | low | The existing `claude_viz.py` already targets python3 >= 3.9. v1.0 keeps that floor. |
| Adapter interface design churn during v1.0 development | medium | medium | Lock the adapter contract (`load()` → IR, `gates()` → list[Gate]) at v0.2 and resist breaking changes until v2.0. |

### 20.2 Product risks

| Risk | Probability | Impact | Mitigation |
|---|:-:|:-:|---|
| "Just another `claude -p` wrapper" perception | medium | medium | The differentiation table (§9) is the marketing answer: chains + auto-gates + TUI + Python API + adapter ecosystem. The composition story (§8) is the architectural answer. |
| Users want a hosted version on day one | medium | medium | Local-only is the v1.0 contract. Surface a "hosted version — let us know if you want this" form on the catalog stub. |
| Plugin marketplace approval delays launch | low | medium | Soft-launch via GitHub + pypi while marketplace listing is in review. |
| Overlap with existing patterns (Ralph loops, OMC) causes confusion | medium | low | The composition story is the answer. Atlas Runner is the runtime under Ralph and under OMC, not a competitor. Adapter interface makes this explicit. |
| Atlas-vs-Atlas-Runner naming confusion | medium | low | The disambiguation block in §7.3 is canonical. It appears in the README, the catalog entry, the docs site, and the launch post. |

### 20.3 Strategic risks

| Risk | Probability | Impact | Mitigation |
|---|:-:|:-:|---|
| Anthropic releases a native runner that subsumes the value | low | high | The structured-log fan-out + the chain runner + the adapter ecosystem are the irreplaceable parts. Even if `claude -p` ships a built-in TUI, the chain runner and the adapter interface remain differentiated. |
| Brand bandwidth — too many WithAgents products to support | medium | medium | Atlas Runner is intentionally narrow (runtime only). Maintenance burden is bounded by the stream-json surface, which is small. Adapters can be auxiliary packages maintained by their respective convention authors. |
| Solo-developer audience too narrow to sustain interest | low | medium | The persona pyramid (§4) widens to small ops teams, platform engineers, AND prompt-convention authors. Atlas Runner v1.0 ships for the solo dev; the other three persona segments come along as adjacent value. |
| Repo extraction delays adoption | low | medium | The in-repo v0 → standalone v1.1 path keeps development velocity high. The cutover is gated on AC-pass + plugin-marketplace stability, not a calendar deadline. |

---

## 21. PR and launch plan (high-level)

Per the `.prompts/` convention used in this repo, the actual launch artifacts live in a separate plan directory at `../../plans/260519-atlas-runner-prd/launch-pack/` (to be created in a follow-on plan). This section sketches the shape.

### 21.1 Launch artifacts (planned, not in this PRD)

| Artifact | Path (planned) | Format |
|---|---|---|
| Launch blog post | `posts/post-NN-atlas-runner/post.md` (NN per §19 Q3) | Standard post body per brand `§4.2` |
| X thread | `posts/post-NN-atlas-runner/social/twitter.md` | 12–18 tweets per brand `§4.5` |
| LinkedIn article | `posts/post-NN-atlas-runner/social/linkedin-article.md` | 1,400–2,600 words |
| LinkedIn teaser | `posts/post-NN-atlas-runner/social/linkedin.md` | 200–300 words |
| Newsletter excerpt | `posts/post-NN-atlas-runner/social/newsletter.md` | 600–900 words |
| HN submission | inside the launch pack | Title 50–70 chars |
| Dev.to cross-post | mirror | Same as canonical post |

### 21.2 Launch sequence

1. **Week 10 D1.** GitHub repo (`atlas-runner`) flips public. pypi package published. Plugin marketplace listing submitted.
2. **Week 10 D2.** Catalog stub goes live at `withagents.dev/products/atlas-runner`.
3. **Week 10 D3.** Launch post publishes. X thread + LinkedIn article go out same day. The Atlas vs. Atlas Runner disambiguation block appears in the lead.
4. **Week 10 D4–D7.** HN submission (early-morning ET window per brand launch convention). Dev.to cross-post. Newsletter excerpt.
5. **Week 11.** Watch issue tracker. First patch release for any v1.0 bugs uncovered.

### 21.3 Success metrics (post-launch)

- **Week 4 post-launch:** 50+ GitHub stars, 100+ plugin installs, 5+ open issues from non-Nick users
- **Week 12 post-launch:** 200+ stars, 500+ installs, at least one external chain spec contributed back to the docs, at least one community-contributed adapter
- **Month 6:** First WithAgents product (Anneal or ValidationForge) explicitly depends on Atlas Runner as runtime

All targets are `[ACCEPTANCE TARGET]` — measured at the dates above, not claimed today.

---

## 22. Glossary

| Term | Definition |
|---|---|
| **Atlas Runner** | This product. The universal headless runtime for any Claude prompt, chain, or plan. |
| **Atlas** (the agent) | The final-plan-writer role inside the Anneal plugin. Lives at `posts/post-19-anneal/post.md` — *"final plan. Writes the executable artifact: phases, file paths, success criteria, validation gates."* Distinct from Atlas Runner the product. The semantic family is intentional: Atlas writes, Atlas Runner runs. |
| **Adapter** | A format-specific input parser. Each adapter exposes `load()` (returns a normalized IR) and `gates()` (returns a list of Gate objects). Adapters bundle convention-specific knowledge so the core stays format-agnostic. |
| **Chain spec** | The declarative YAML or TOML format Atlas Runner uses to define a multi-step chain — steps, gates, defaults. |
| **DAG spec** | The parallel-step format (deferred to v2.0). Like a chain spec but with `depends_on` per node so two prompts can run in parallel and a third can depend on both. |
| **headless run** | A `claude -p` invocation with no interactive prompts; reads input from a prompt file or stdin, emits stream-json. |
| **stream-json** | The output format produced by `claude -p --output-format stream-json`. JSON lines, one event per line. |
| **chain** | An ordered sequence of headless runs with gates between them. |
| **gate** | A declarative check evaluated after a chain step to decide whether to continue. |
| **run id** | A unique identifier for one headless run; used as a filename prefix for the 8 log layers. |
| **session id** | The Claude-side identifier returned in the `system.init` event; used by `--resume`. |
| **8 log layers** | The 8 files Atlas Runner writes per run: `.raw.log`, `.jsonl`, `.events.jsonl`, `.tools.csv`, `.agents.jsonl`, `.tokens.csv`, `.errors.log`, `.debug.log` (plus `.summary.json` and `.session`). |
| **TUI** | The `rich`-based live terminal dashboard, the cockpit per brand `§1.5`. |
| **composition story** | The brand convention for positioning a product within Plan → build → validate → consensus → ship. Atlas Runner sits underneath all of those. |
| **PST** | Product Site Template — the contract every product page on `withagents.dev` honors per `../../CLAUDE.md`. |
| **Iron Rules** | The non-negotiable validation rules from ValidationForge — see `../../.claude/CLAUDE.md`. |
| **field journal** | The series register self-description per brand `§1.1`. |
| **repo extraction milestone** | The v1.1 cutover from in-repo development (at `tools/atlas-runner/`) to standalone repo (`github.com/krzemienski/atlas-runner`). Per canonical-topology §5c orphan rule. |

---

## 23. Cross-references

- In-repo source v0: [`../../scripts/headless/run-claude.sh`](../../scripts/headless/run-claude.sh) · [`../../scripts/headless/claude_viz.py`](../../scripts/headless/claude_viz.py) · [`../../scripts/headless/run-brand-voice-chain.sh`](../../scripts/headless/run-brand-voice-chain.sh)
- Example caller: [`../../run-iter-9.sh`](../../run-iter-9.sh)
- Atlas (the agent) reference: [`../../posts/post-19-anneal/post.md`](../../posts/post-19-anneal/post.md)
- PRD structural anchor: [`../../validationforge/PRD.md`](../../validationforge/PRD.md)
- Brand voice canon: [`../../.claude/brand-voice-guidelines.md`](../../.claude/brand-voice-guidelines.md) (v1.2)
- Brand voice reference: [`../../docs/brand-voice-reference.md`](../../docs/brand-voice-reference.md)
- Product topology: [`../../docs/product-topology.md`](../../docs/product-topology.md)
- Canonical topology: [`../../docs/canonical-topology.md`](../../docs/canonical-topology.md) (§5c orphan rule for repo extraction)
- Iron Rules: [`../../.claude/CLAUDE.md`](../../.claude/CLAUDE.md)
- DESIGN.md (Operator Console aesthetic): [`../../DESIGN.md`](../../DESIGN.md)
- Companion summary: [`PRD-SUMMARY.md`](PRD-SUMMARY.md)

---

*End of Atlas Runner v2.0 PRD draft. Evidence or it didn't happen.*
