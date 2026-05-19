# Atlas Runner — PRD summary (one-pager)

**Version:** 2.0.0-draft summary | **Date:** 2026-05-19 | **Author:** Nick Krzemienski
**Full PRD:** [`PRD.md`](PRD.md)
**Canonical wordmark:** **Atlas Runner** (two words, TitleCase).
**One-sentence use case:** Universal headless runtime for any Claude prompt, chain, or plan — format-agnostic, 8 log layers, live TUI, session resume.

> **Disambiguation:** "Atlas" is the existing final-plan-writer agent inside Anneal (per `posts/post-19-anneal/post.md` — "final plan. Writes the executable artifact: phases, file paths, success criteria, validation gates"). "Atlas Runner" is the product that RUNS plans that Atlas writes — and any other prompt or chain thrown at it. The overlap is intentional: Atlas writes, Atlas Runner runs. Two surfaces, one semantic family.

---

## Why now (5 bullets)

- The in-repo v0 at [`../../scripts/headless/`](../../scripts/headless/) — 233 + 774 + 275 lines across `run-claude.sh`, `claude_viz.py`, `run-brand-voice-chain.sh` — has been rewritten from scratch for 5+ projects. Every prompt convention (`.prompts/`, ralph loops, `.planning/`, `.specs/`, ad-hoc bash) had to re-implement the same primitives: log fan-out, session resume, chain gating, TUI. Atlas Runner consolidates them.
- Every WithAgents product needs the same runtime underneath. Anneal writes plans, ValidationForge verifies, Crucible refuses fake completion — all of them execute through `claude -p`. Atlas Runner is the shared layer.
- The pattern is well-known but unpackaged. No Claude Code plugin currently ships the 8-layer log fan-out + the live TUI + the chain runner + a generic adapter surface as one product. Solo developers reinvent it; small ops teams cargo-cult bash; platform engineers can't ship it past security review.
- The Claude Agent SDK exists and gives Atlas Runner a clean composition surface in Python. v1.0 ships both a bash CLI (drop-in compatible with the existing env-var contract) and a Python package (`from atlas_runner import Runner, Chain`), plus a documented adapter interface so prompt-convention-specific knowledge does not leak into the core.
- The product gate is met today. Per `../../docs/product-topology.md §1` — installable, public, standalone, one-sentence use case. All four are satisfiable at v1.0 launch.

---

## What's broadened in v2 of this PRD

Atlas Runner is **agnostic to any plan or meta-prompt format or workflow.** The brand-voice 4-prompt chain referenced in the original draft is ONE example, not the canonical use case. The product accepts:

- A single prompt file (any path, any format — markdown, plain text, YAML frontmatter, raw)
- A chain spec (declarative YAML or TOML) defining N steps with gates between them
- A meta-prompt artifact (the create-meta-prompts skill output convention)
- A Ralph-style self-referential loop spec
- A DAG spec (parallel-step dependency graph; v2.0 milestone)
- Direct API invocation from Python via the Claude Agent SDK

It does NOT care whether the prompts come from the WithAgents convention, the create-meta-prompts skill, oh-my-claudecode, Ralph, kiro, spec-kit, or hand-written markdown. It runs what it's given.

---

## v1.0 acceptance criteria (top 10)

The full list of 28 is in [`PRD.md §17`](PRD.md#17-acceptance-criteria-for-v10). The 10 that gate launch:

1. **AC-01** — `atlas-runner run prompt.md` produces all 8 log files plus `.summary.json` and `.session`, none empty.
2. **AC-02** — `.session` file contains a valid Claude session id (`[a-f0-9-]{36}`).
3. **AC-03** — `atlas-runner resume <run-id>` re-invokes with `--resume` from the captured session.
4. **AC-04** — TUI renders all 6 panels in a 100×40 terminal (header, progress, tool counts, recent tools, subagents, tokens, errors, last text).
5. **AC-06** — `atlas-runner chain chain.yaml` halts at the first failed gate.
6. **AC-08** — `Runner(...).run()` returns a `RunResult` with non-empty `session_id` and `summary`.
7. **AC-09** — `Chain.from_yaml(...).run()` runs a 4-step chain matching `run-brand-voice-chain.sh` semantics.
8. **AC-10** — Plugin installs cleanly via `claude plugin install` and registers `/atlas-runner:run` + `/atlas-runner:chain`.
9. **AC-25** — Runs a prompt file from any path with no `.prompts/`-style folder structure required (agnostic input).
10. **AC-28** — `from atlas_runner import run; result = run(prompt_or_chain)` returns a typed result (Python Agent SDK composition).

Validation is gated by ValidationForge's `/validate` against the Atlas Runner repo. No mocks. No fake metrics. Evidence captured per the Iron Rules.

---

## The 3 must-have features

1. **Agnostic single-prompt headless run with 8-layer log fan-out.** `atlas-runner run <prompt-file>` invokes `claude -p` with sane defaults — accepting any prompt file path with no folder-structure requirements. Fans out raw / jsonl / events / tools / agents / tokens / errors / debug logs, captures the session id for one-command resume, shows a `rich`-based live TUI by default. Format detection (`--format prompt | chain | dag | meta-prompt | ralph | stdin`) handles the input shape.

2. **Declarative chain runner with auto-gates + adapter interface.** `atlas-runner chain chain.yaml` runs an ordered list of prompts with declarative gates (`file_exists`, `file_does_not_match`, `exit_code_zero`, `summary_field_equals`) between steps. Adapters (`adapters/withagents-prompts.py`, `adapters/ralph-loop.py`, `adapters/oh-my-claudecode-autopilot.py`, `adapters/create-meta-prompts.py`) ingest convention-specific shapes without polluting the core. New conventions = new adapters, not core changes.

3. **Two distribution surfaces sharing one core.** Atlas Runner ships as both a Claude Code plugin AND a pypi package. Both load the same `atlas_runner.core` library. The bash CLI is for shell workflows; the Python package exposes `Runner`, `Chain`, `Step`, `Gate`, an async `events()` generator, and a top-level `atlas_runner.run(prompt_or_chain)` for Claude Agent SDK composition.

---

## Composition story (one diagram, in words)

`Plan → build → validate → consensus → ship`. Anneal sits at Plan. ValidationForge sits at Validate. Multi-Agent Consensus and Crucible sit at Consensus. Atlas Runner sits **underneath all of them** — it is the runtime that actually executes the `claude -p` invocations each phase requires. Anneal's 9-agent plan is a chain Atlas Runner runs. ValidationForge's per-journey validation is a chain Atlas Runner runs. Crucible's three reviewers are three Atlas Runner runs in parallel. Atlas Runner is the cockpit. The other products are the route.

Atlas Runner is also NOT a competitor to prompt-convention products (create-meta-prompts, Ralph, oh-my-claudecode autopilot, kiro, spec-kit). It is the **runtime layer underneath any of them.** Each prompt convention can ship an adapter; Atlas Runner runs it.

---

## Repo extraction milestone

Atlas Runner is **future infrastructure** that will eventually live as its own repo with its own remote. Initially developed in this repo as `tools/atlas-runner/` (or extracted from `scripts/headless/`), the long-term home is a standalone repo. Per canonical-topology §5c orphan rule — once it's its own thing, it doesn't live at `blog-series/` root. See PRD §14.x.

- **v0.1 → v1.0 (in-repo):** lives at `tools/atlas-runner/` during development
- **v1.1 (NEW REPO):** extracted to `github.com/krzemienski/atlas-runner` (slug TBC), published to pypi as `atlas-runner`, listed in WithAgents products catalog

---

## Open questions — ✅ ALL RESOLVED 2026-05-19

<open_questions>
All 14 questions and 6 secondary items (license, accent, telemetry, CLI form, subdomain, cutover discipline) resolved 2026-05-19.
See [`DECISIONS-LOCKED.md`](DECISIONS-LOCKED.md) for canonical answers and the 17-item follow-up work registry.

Key locks at a glance:
- **Q1** Atlas Runner — final name. Intentional Atlas-agent / Atlas-Runner-product overlap.
- **Q2** pypi slug — `atlas-runner` primary, `wa-atlas-runner` fallback.
- **Q3** Series post — dedicated `post-34-atlas-runner` (requires `series_total` 33→34 migration as follow-up).
- **Q4** Tier — Tier-1 apex at v1.0; Tier-2 promotion at v1.1 cutover or 15-page docs threshold.
- **Q5** Tier-2 accent — deep teal `#0ea5b7`.
- **Q6** Chain spec — YAML, Atlas-Runner-native dialect.
- **Q7** Ralph-loop — adapter-only in v1.0; first-class loop directive deferred to v2.0.
- **Q8** OMC — v1.x adapter (post-cutover).
- **Q9** License — MIT.
- **Q10** Hosted mode — local-only v1.0; hosted deferred to v2.x.
- **Q11** v1.0 adapters — six: `raw-prompt-file`, `chain-spec`, `withagents-prompts`, `create-meta-prompts`, `stdin`, `anneal`.
- **Q12** Chain spec inheritance — Atlas-Runner-native, intentionally minimal.
- **Q13** DAG executor packaging — stay in core at v2.0.
- **Q14** Anneal integration — both first-class `--from-anneal` flag AND `anneal` adapter.
- **S1–S6** secondary locks: no remote telemetry v1.0, CLI command `atlas-runner` (long form), subdomain `atlas-runner.withagents.dev`, archive discipline at v1.1 cutover, CLAUDE.md row at v1.0 ship, no new product slogan.

Follow-up work registry (17 items) tracked in [`DECISIONS-LOCKED.md`](DECISIONS-LOCKED.md) under "Follow-up work registry". v0.1 development is unblocked.
</open_questions>

---

## CTA

Open issue on `https://github.com/krzemienski/atlas-runner` (slug TBC) · branch from this PRD.

---

*Companion full PRD: [`PRD.md`](PRD.md). Evidence or it didn't happen.*
