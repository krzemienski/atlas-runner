# Changelog

All notable changes to Atlas Runner land here. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased] — v0.1.0

Initial extraction from the in-repo headless-runner pattern. See PRD.md and DECISIONS-LOCKED.md.

### Added
- `bin/atlas-runner` — generic bash CLI, the v0.1 production runtime.
- `scripts/claude_viz.py` — live TUI visualizer with `rich`-based panel layout.
- Python package skeleton at `src/atlas_runner/` — public API contract for v1.0 (Runner, Chain, Step, Gate, top-level `run()`). All public methods raise `NotImplementedError` pointing to the v1.0 milestone.
- Six adapter skeletons under `src/atlas_runner/adapters/`: raw-prompt-file, chain-spec, withagents-prompts, create-meta-prompts, stdin, anneal.
- `.claude-plugin/plugin.json` + `marketplace.json` — Claude Code plugin manifests.
- `pyproject.toml` — PEP 621 metadata, MIT license, Python ≥ 3.10, optional `[tui]` dep on `rich`.
- Engineering doc suite under `docs/` (SYSTEM-DESIGN, ARCHITECTURE, INSTALL, QUICKSTART, cli-reference, python-api, chain-spec, adapter-interface, tui-spec, security-model, validation-strategy, troubleshooting).
- Ten Architecture Decision Records under `docs/adr/` documenting the 20 locked decisions.
- Three YAML chain-spec examples under `examples/chain-spec/`.
- Three Python API examples under `examples/python-api/`.
- One real-world bash chain runner under `examples/chain-runner/` (the brand-voice v1.2 four-prompt chain) plus a historical example caller.
- One real-world prompt chain under `examples/prompt-chains/brand-voice-v1.2/` (four prompts: voice gates, PR draft, comprehensive sweep plan, sweep do).

### Notes
- v0.1 ships the bash runtime + Python skeleton. v1.0 replaces the bash runtime with native Python.
- 8 log layers per run: raw, jsonl, events, tools, agents, tokens, errors, debug. Plus session id capture for one-command resume.
- Default flags: `claude-opus-4-7`, 250 turns, `acceptEdits` permission mode, MCP timeout 600 s.

### Extracted from
- `withagents.dev` blog-series repo, `scripts/headless/` directory. Original commits 2026-04-29 → 2026-05-19.

---

## Release plan

Per PRD §18 + DECISIONS-LOCKED.md:

| Version | Milestone | Notes |
|---|---|---|
| v0.1 | Bash runtime parity (current cutover) | The bash CLI, the TUI, the chain runner pattern |
| v0.5 | YAML chain spec + first adapter | Chain spec dialect frozen, raw-prompt-file adapter implemented |
| v1.0 | Python SDK + plugin manifest | All six v1.0 adapters, Python API contract honored, Claude Code plugin live |
| v1.1 | Repo extraction cutover | This repo is now standalone (already done). pypi publish, withagents.dev/products/atlas-runner Tier-1 listing |
| v2.0 | DAG executor + parallel steps | Loop directive, parallel-step support, Ralph adapter |
