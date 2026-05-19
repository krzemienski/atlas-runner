# ADR-0009: DAG executor stays in core (when it lands at v2.0)

**Status:** Accepted
**Date:** 2026-05-19
**Locked decision:** Q13 in [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md)

## Context

The v1.0 chain runner is strictly sequential — an ordered list of steps with gates between them. v2.0 will introduce a DAG executor that supports parallel branches, fan-out / fan-in, and conditional step skipping. The architectural question at lock time was packaging: when the DAG executor lands, should it live inside `atlas_runner.core` or ship as a separate package (`atlas-runner-dag` or similar)?

The split-package argument:

- Users who only need sequential chains do not install the DAG executor's dependencies (whatever those turn out to be — likely an async scheduler).
- The core stays smaller, faster to install, easier to reason about.
- The DAG executor can iterate independently of the core's release cadence.

The keep-in-core argument:

- The DAG executor is not a different runtime — it is a generalization of the sequential one. Parallel branches are still made of `Step` objects with `Gate` objects between them.
- The user-facing API would be confusing: `pip install atlas-runner` plus `pip install atlas-runner-dag` for one capability. Two installs for one feature.
- The adapter interface is the splitting line in the architecture. Executor variants are not.

## Decision

**The DAG executor stays in `atlas_runner.core`** when it lands at v2.0. No separate package. Installing `atlas-runner` continues to install everything users need to run any supported chain shape — sequential, DAG, or future variants.

The v1.0 → v2.0 path:

| Surface | v1.0 | v2.0 |
|---|---|---|
| `Chain` class | Sequential steps with optional gates | Sequential steps with optional gates AND parallel branches |
| `Chain.from_yaml` | Reads the v1.0 dialect | Reads v1.0 dialect; an additional `parallel:` block extends it |
| Executor | `ChainRunner` (sequential) | `ChainRunner` (extended to parallel branches) |
| Public API | `Runner`, `Chain`, `Step`, `Gate` | Same four; `Step` gains optional `depends_on` field |

The chain-spec YAML dialect (ADR-0003) extends rather than replaces. v1.0 chain specs run unchanged under the v2.0 executor.

## Consequences

Benefits:

- One install. `pip install atlas-runner` gives users sequential chains today and DAG chains at v2.0 with no second install step.
- Cohesion over isolation. The core is opinionated and self-contained. The split between "core" and "adapters" stays the only meaningful internal boundary.
- API stability. Users who write Python code against `Chain` and `Step` at v1.0 do not have their imports break when the DAG executor lands. The added `depends_on` field on `Step` is opt-in.

Costs:

- The core gets larger over time. The DAG executor will bring scheduling logic, dependency-graph resolution, and likely a concurrency abstraction. Users on slow networks pay the install cost even if they only run sequential chains.
- Versioning gets harder. A bug in the DAG executor will ship a `atlas-runner` patch release that sequential-only users see no value from.
- If a future user wants to swap the executor (a custom scheduler, a workflow-engine integration), the core's executor is the harder thing to replace than a pluggable executor would be.

The follow-up work item DAG-001 is the v2.0 implementation. The decision is the packaging direction, not the implementation timeline.

## Cross-references

- Locked decision: [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md) §Q13
- Follow-up work: DAG-001 (deferred to v2.0)
- PRD context: [`../../PRD.md`](../../PRD.md) §6, §10.6, §18
- Related ADR: [0003-yaml-chain-spec.md](0003-yaml-chain-spec.md) — chain spec dialect extends rather than replaces
