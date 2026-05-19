# Architecture Decision Records

This directory captures the design decisions that shape Atlas Runner. Each ADR documents a single decision, the context that forced it, the alternatives considered, and the tradeoffs the team accepted. ADRs are append-only — superseding a decision means writing a new ADR that references the old one, never editing history.

## Format

Atlas Runner uses the lightweight ADR template popularized by Michael Nygard. Every file has five sections:

| Section | Purpose |
|---|---|
| Status | One of: Proposed, Accepted, Superseded by ADR-NNNN, Deprecated |
| Context | What forced the decision — pressures, constraints, prior state |
| Decision | The position taken, in plain language |
| Consequences | What the decision costs — both benefits and downsides |
| Cross-references | Links to PRD sections, locked decisions, related ADRs |

ADRs are numbered sequentially with a four-digit prefix. The number never changes; if an ADR is superseded, the new ADR gets the next number and the old one is marked `Superseded by ADR-NNNN`.

## Source of truth

Every ADR here is grounded in [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md), the canonical record of the 20 decisions locked on 2026-05-19. Where this directory and `DECISIONS-LOCKED.md` disagree, `DECISIONS-LOCKED.md` wins until a new ADR explicitly supersedes it.

## Index

| ADR | Decision | Status | Lock reference |
|---|---|---|---|
| [0001](0001-name-atlas-runner.md) | Name the product Atlas Runner — accept the deliberate Atlas-agent overlap | Accepted | Q1 |
| [0002](0002-pypi-slug.md) | Reserve `atlas-runner` on pypi with a documented fallback chain | Accepted | Q2 |
| [0003](0003-yaml-chain-spec.md) | Use YAML for the chain spec, native dialect, intentionally minimal | Accepted | Q6 + Q12 |
| [0004](0004-six-v1-adapters.md) | Ship six built-in adapters at v1.0, defer four others to v1.x | Accepted | Q11 |
| [0005](0005-mit-license.md) | License under MIT to match WithAgents product convention | Accepted | Q9 |
| [0006](0006-local-only-v1.md) | Ship local-only in v1.0 — no hosted mode, no remote telemetry | Accepted | Q10 + S1 |
| [0007](0007-tier-1-launch.md) | Launch as a Tier-1 catalog entry; promote to Tier-2 subdomain on trigger | Accepted | Q4 |
| [0008](0008-cli-command-form.md) | Use `atlas-runner` as the CLI binary name; no short `atlas` alias | Accepted | S2 |
| [0009](0009-stay-in-core-dag.md) | Keep the v2.0 DAG executor inside core, not a separate package | Accepted | Q13 |
| [0010](0010-anneal-integration.md) | Anneal integration takes both a CLI flag and an adapter | Accepted | Q14 |

## When to write a new ADR

A new ADR is warranted when a decision:

1. Changes the contract Atlas Runner exposes to users, adapters, or downstream consumers
2. Crosses a versioning boundary (anything that breaks backward compatibility)
3. Locks an architectural tradeoff that future maintainers will need the rationale for
4. Supersedes an existing ADR

Routine implementation choices that do not shape the contract belong in code comments, PR descriptions, or the changelog — not ADRs. The bar is "would a maintainer six months from now need to know why this was decided?"

## Cross-references

- Full PRD: [`../../PRD.md`](../../PRD.md)
- One-pager: [`../../PRD-SUMMARY.md`](../../PRD-SUMMARY.md)
- Locked decisions: [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md)
- Follow-up registry: same file, section "Follow-up work registry"
