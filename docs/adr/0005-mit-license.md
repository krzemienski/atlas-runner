# ADR-0005: License under MIT

**Status:** Accepted
**Date:** 2026-05-19
**Locked decision:** Q9 in [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md)

## Context

Every WithAgents product ships under MIT — ValidationForge, Anneal, Multi-Agent Consensus, Crucible. Atlas Runner is the runtime layer underneath these products. The license question was whether to inherit the brand default or deviate.

Three license families were on the table:

| License | Position |
|---|---|
| MIT | WithAgents default. Permissive. No restrictions on derivative work. |
| Apache 2.0 | Explicit patent grant. Slightly more enforcement overhead. |
| GPL family | Copyleft. Would force downstream products that link to Atlas Runner into the same license — at odds with the MIT-licensed WithAgents products that compose with it. |

The value Atlas Runner provides is in the abstraction (the 8 log layers, the session resume, the adapter interface, the live TUI) — not in license terms. Copyleft would constrain composition with the other WithAgents products. Apache 2.0's patent grant is meaningful for some projects but not load-bearing for a runtime CLI.

## Decision

**MIT**. The `LICENSE` file ships in the repo root and in the published pypi package. The `pyproject.toml` `license = { file = "LICENSE" }` field points at it. The plugin manifest `.claude-plugin/plugin.json` carries `"license": "MIT"`. The pypi classifier is `License :: OSI Approved :: MIT License`.

The MIT text is the standard SPDX-published version with two substitutions: year = 2026, copyright holder = Nick Krzemienski.

## Consequences

Benefits:

- Composition with the other MIT-licensed WithAgents products has no license friction. Anneal, ValidationForge, Multi-Agent Consensus, Crucible can all link to Atlas Runner without forcing relicensing.
- Enterprise adoption is unblocked. MIT passes most internal legal reviews without negotiation.
- The license is short enough that contributors can read it once and understand the obligations.

Costs:

- MIT has no explicit patent grant. If a contributor's contribution touches a patented technique, the patent grant is implicit-by-contribution, not stated. Apache 2.0 would be more defensive on this axis.
- Anyone can fork Atlas Runner, rename it, and sell support against it. This is a feature of permissive licensing, not a bug — but it is a real consequence.

The follow-up work item LICENSE-001 (in `DECISIONS-LOCKED.md`) tracks the license file landing in the repo at v0.1 and in the standalone repo at v1.1. Both have shipped.

## Cross-references

- Locked decision: [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md) §Q9
- Follow-up work: LICENSE-001
- License file: [`../../LICENSE`](../../LICENSE)
- PRD context: [`../../PRD.md`](../../PRD.md) §14, §22
