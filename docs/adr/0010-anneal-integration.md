# ADR-0010: Anneal integration via both a CLI flag and an adapter

**Status:** Accepted
**Date:** 2026-05-19
**Locked decision:** Q14 in [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md)

## Context

Anneal writes plans. Atlas Runner runs them. The integration is the strongest demonstration of the WithAgents composition story (Plan → build → validate → consensus → ship). The question at lock time was the shape of the integration — a first-class CLI flag, an adapter that other entry points reach through, or both.

Three candidate shapes:

| Shape | Strength | Weakness |
|---|---|---|
| First-class CLI flag — `atlas-runner --from-anneal <plan-dir>` | One-line demo. The CLI experience reads as a single coherent thing | If the only path is the flag, the integration cannot be composed inside a larger chain spec |
| Adapter — `--adapter anneal --input <plan-dir>` or auto-detect | Composable. Chain specs can include an Anneal phase as one step among many | Less ergonomic for the one-line demo case |
| Both | The flag is sugar; the adapter is the mechanism | Two surfaces to keep aligned |

The composition story argued for both. The one-line demo (`atlas-runner --from-anneal ~/anneal-runs/temper-260422-productize-anneal/`) needs the flag for ergonomics. Larger chains that include an Anneal plan as one of many phases need the adapter for composability.

## Decision

**Both paths ship at v1.0.** The CLI flag `--from-anneal <plan-dir>` is sugar that resolves to the `anneal` adapter under the hood. The adapter is the underlying mechanism reachable from chain specs and the Python API.

The two surfaces, side by side:

```bash
# CLI flag — one-line demo case
atlas-runner --from-anneal ~/anneal-runs/temper-260422-productize-anneal/

# Adapter, explicit — equivalent
atlas-runner --adapter anneal --input ~/anneal-runs/temper-260422-productize-anneal/

# Adapter inside a chain spec
# (chain.yaml)
steps:
  - name: run-anneal-plan
    adapter: anneal
    input: ./anneal-runs/temper-260422-productize-anneal/
    gate:
      type: file_exists
      path: ./anneal-runs/temper-260422-productize-anneal/.validated
```

The Python API exposes both as well: `Chain.from_anneal(plan_dir)` classmethod returns the same `Chain` an explicit adapter call would build.

## Consequences

Benefits:

- The one-line demo lands. `atlas-runner --from-anneal <plan-dir>` is the marketing-line example the composition story needs.
- The adapter is composable. An Anneal plan can be one step in a larger chain, and the integration runs through the same gate machinery as every other step.
- Three call sites — bash flag, chain-spec step, Python API — all resolve to the same adapter code path. Behavior stays consistent across surfaces.

Costs:

- Two CLI surfaces (`--from-anneal` and `--adapter anneal`) mean two places to document and two places to keep aligned if the adapter contract evolves. Tests need to cover both paths.
- The `--from-anneal` flag is precedent-setting. If `--from-kiro`, `--from-spec-kit`, and `--from-ralph` follow, the CLI surface grows fast. The decision does not pre-commit to building parallel flags for the other adapters — each one earns its flag separately or it stays adapter-only.

The follow-up work item ANNEAL-001 (document the canonical Anneal plan directory schema — required files, optional files, validation rules) is tracked in `DECISIONS-LOCKED.md`. The adapter contract depends on knowing what an "Anneal plan directory" looks like.

## Cross-references

- Locked decision: [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md) §Q14
- Follow-up work: ANNEAL-001
- PRD context: [`../../PRD.md`](../../PRD.md) §8, §10 (SH-09), §11, §13.5
- Adapter contract: [`../adapter-interface.md`](../adapter-interface.md)
- Related ADR: [0004-six-v1-adapters.md](0004-six-v1-adapters.md) — `anneal` is one of the six v1.0 adapters
