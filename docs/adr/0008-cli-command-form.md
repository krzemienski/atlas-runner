# ADR-0008: CLI binary is `atlas-runner` — no `atlas` short alias

**Status:** Accepted
**Date:** 2026-05-19
**Locked decision:** S2 in [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md)

## Context

The product name is Atlas Runner (ADR-0001). The pypi slug is `atlas-runner` (ADR-0002). The CLI binary name had three candidates:

| Candidate | Pros | Cons |
|---|---|---|
| `atlas-runner` (long) | Matches the slug, the wordmark, the eventual subdomain | Eight characters before any tab completion |
| `atlas` (short) | Five characters; ergonomic at the shell | Collides with the Atlas agent inside Anneal in Claude Code skill registry and CLI completion |
| Both — long binary plus short alias | Ergonomic AND disambiguated | Two surfaces to maintain; alias semantics drift over time |

The disambiguation pressure is real. Inside a session running Anneal, a user typing `atlas` in a shell could reasonably expect the Atlas agent surface, the planner agent, or — confusingly — both. Claude Code's skill registry lists skills by name; a binary called `atlas` in the user's PATH could shadow or be shadowed by Anneal-internal references.

## Decision

The CLI binary is **`atlas-runner`** — long form, hyphenated. **No short `atlas` alias.** Users who want shorter invocation can set their own shell alias (`alias ar=atlas-runner`) but the project does not ship one.

The same form holds across every distribution surface:

| Surface | Form |
|---|---|
| pypi slug | `atlas-runner` |
| CLI binary | `atlas-runner` |
| Python import | `atlas_runner` (underscores; Python module convention) |
| Plugin slash commands | `/atlas-runner:run`, `/atlas-runner:chain`, `/atlas-runner:resume` |
| Eventual subdomain | `atlas-runner.withagents.dev` (per ADR-0007) |
| Prose wordmark | Atlas Runner (two words, TitleCase) |

## Consequences

Benefits:

- Disambiguation is unambiguous in every machine context. Tab completion on `atlas-` produces exactly one result. The skill registry shows `atlas-runner:*` commands without colliding with anything else.
- One surface to document. The CLI reference, the install doc, the troubleshooting guide all reference `atlas-runner`. There is no second form for users to discover or for documentation to track.
- Single rename target. If a future version renames the product, one binary name moves. A binary plus an alias would require coordinating two renames.

Costs:

- Twelve characters is more keystrokes than five. Power users will set local shell aliases. The project documentation references the long form throughout; user-local aliases stay user-local.
- Shell completion for `atlas-` partially helps. The first three letters are not unique on most systems (atlas is a common project name in unrelated tools); users who type `at` may get multiple completions depending on what else they have installed.

The decision does not foreclose a future short alias. If usage data (after telemetry lands per ADR-0006 follow-up) shows that the long form is the friction point, a short alias can be added in a later version with its own ADR. v1.0 ships one binary.

## Cross-references

- Locked decision: [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md) §S2
- PRD context: [`../../PRD.md`](../../PRD.md) §10, §13
- Related ADRs: [0001-name-atlas-runner.md](0001-name-atlas-runner.md), [0002-pypi-slug.md](0002-pypi-slug.md), [0007-tier-1-launch.md](0007-tier-1-launch.md)
