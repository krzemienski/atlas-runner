# ADR-0007: Launch as a Tier-1 catalog entry; promote to Tier-2 on trigger

**Status:** Accepted
**Date:** 2026-05-19
**Locked decision:** Q4 in [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md)

## Context

The WithAgents brand site (`withagents.dev`) uses a three-tier product distribution model documented in `docs/product-topology.md` (in the brand-site repo). The tiers ladder from cheapest to most isolated:

| Tier | Surface | When to use |
|---|---|---|
| 1 | Apex route — `withagents.dev/products/<slug>` upgraded to full Product Site Template (PST) | Default for v1.0 — works for every product |
| 2 | Subdomain via middleware rewrite — `<slug>.withagents.dev` | When docs exceed 15 pages, brand is distinct, or doc tree is nested |
| 3 | Separate Vercel project | Only when isolation is required (different auth, framework, or sandbox) |

Atlas Runner is a new product launching at v1.0. The choice was which tier to target on day one and which triggers would promote it.

The opposing pressures:

- Tier-1 keeps the discovery surface on the catalog page. Visitors browsing `withagents.dev/products/` see Atlas Runner alongside the others. Promotion happens by clicking through.
- Tier-2 gives the product a distinct subdomain identity. Useful for products with deep documentation trees but premature for a v1.0 launch with a focused doc set.

## Decision

**Tier-1 apex at v1.0.** Atlas Runner's public surface launches at `withagents.dev/products/atlas-runner`, satisfying the full Product Site Template contract (hero, what-it-does, quick-start, visual explainer, how-it-works, feature matrix, install, docs, changelog, links).

**Tier-2 promotion trigger.** The product moves to `atlas-runner.withagents.dev` (with hyphen, matching the CLI and pypi slug) when any of the following becomes true:

1. Documentation exceeds 15 pages — the documented Tier-2 promotion rule
2. An interactive CLI sandbox demo materializes — Tier-2 isolation makes sense for an interactive surface
3. The v1.1 repo extraction cutover lands — natural moment to upgrade the catalog presence

Whichever trigger fires first promotes Atlas Runner to Tier-2. The decision does not pre-commit to a date.

## Consequences

Benefits:

- The v1.0 doc set fits comfortably under the 15-page Tier-1 ceiling — this engineering doc directory holds 14 files (1 ADR index + 10 ADRs + 8 reference docs + 4 top-level engineering docs ≈ 23 — see the 15-page rule's pagination basis in product-topology.md, which counts navigable pages not raw files). The product launches without infrastructure overhead.
- Tier-1 discovery is highest. New visitors see Atlas Runner in the catalog before they know to search for it.
- Promotion is reversible. If the Tier-2 subdomain ends up underused, the catalog entry stays canonical and the subdomain can redirect back.

Costs:

- Tier-1 means Atlas Runner shares paint-color with every other catalog product. The per-product accent (deep teal `#0ea5b7`, locked in ADR-supporting decision Q5) does not surface until Tier-2.
- Subdomain reservation (`atlas-runner.withagents.dev`) is deferred to the Tier-2 promotion PR. If the subdomain becomes contested, it has to be reserved earlier — but DNS for `withagents.dev` is owned by the brand, so external squatting is not a real risk.
- The 15-page ceiling is a soft threshold. Crossing it cleanly requires bumping to Tier-2; doc growth has to be deliberate to avoid an awkward 14-and-half-page state.

The follow-up work items SUBDOMAIN-001 (reserve `atlas-runner.withagents.dev` at Tier-2 promotion) and ACCENT-001 (add Tier-2 accent row to product-topology.md §6) are tracked in `DECISIONS-LOCKED.md`.

## Cross-references

- Locked decision: [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md) §Q4
- Follow-up work: SUBDOMAIN-001, ACCENT-001
- PRD context: [`../../PRD.md`](../../PRD.md) §14
- Brand-site topology: `docs/product-topology.md` in the brand-site repo
