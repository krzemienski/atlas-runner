# ADR-0001: Name the product Atlas Runner

**Status:** Accepted
**Date:** 2026-05-19
**Locked decision:** Q1 in [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md)

## Context

The product needed a name. The shortlist from PRD §7 included five candidates: Helmsman, Conduit, Steerage, Foreman, and Cascade. A sixth option emerged late: Atlas Runner — extending the existing Atlas agent name from Anneal.

Atlas already exists in the brand universe. Inside Anneal, Atlas is the final-plan-writer agent — the one that "writes the executable artifact: phases, file paths, success criteria, validation gates" (per `posts/post-19-anneal/post.md`). Two surfaces with the same root carried real risk of naming collision in the Claude Code skill registry, in CLI completion, and in user mental models.

The opposing pressure: the composition story (Plan → build → validate → consensus → ship) becomes considerably stronger when the runtime that executes plans wears the name of the agent that writes them. Atlas writes the route, Atlas Runner drives it.

## Decision

Canonical wordmark is **Atlas Runner** — two words, TitleCase. The overlap with the Atlas agent in Anneal is intentional and load-bearing, not accidental. The pypi slug, CLI binary, and eventual subdomain all use the hyphenated form `atlas-runner`.

The disambiguation pattern documented in PRD §7.3, §22, and AC-24 holds:

| Surface | What it is | Where it lives |
|---|---|---|
| Atlas | Agent | Inside Anneal — writes plans |
| Atlas Runner | Product | The runtime that runs plans Atlas writes |

The product never identifies itself simply as "Atlas" in user-facing prose. The CLI binary is `atlas-runner`. Documentation always uses the full wordmark.

## Consequences

Benefits the decision accepts:

- The composition story becomes one-line teachable: Atlas writes, Atlas Runner runs.
- The shared semantic family reinforces the WithAgents product graph rather than fragmenting it.
- The hyphenated form (`atlas-runner`) is unambiguous in every machine context — pypi, CLI completion, skill registry, subdomain.

Costs the decision accepts:

- Users encountering Atlas Runner before Anneal may hear "Atlas Runner" and assume Atlas is also a product. Docs must front-load the disambiguation.
- Search results for "atlas" will surface both surfaces — neither is precisely targetable without the qualifier.
- The five rejected candidates (Helmsman, Conduit, Steerage, Foreman, Cascade) stay listed in PRD §7 for audit purposes, which creates a permanent footprint for a road not taken.

The decision does not foreclose later renaming. If the Atlas / Atlas Runner pairing produces confusion at scale, the product can rename without breaking the runtime contract — the bash CLI's env-var surface and the Python package's import names are the load-bearing identifiers, not the wordmark.

## Cross-references

- Locked decision: [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md) §Q1
- PRD context: [`../../PRD.md`](../../PRD.md) §1, §7, §22
- Atlas agent origin: post-19 anneal (referenced in `DECISIONS-LOCKED.md`)
- Related ADR: [0008-cli-command-form.md](0008-cli-command-form.md) — the hyphenated CLI form follows from this naming decision
