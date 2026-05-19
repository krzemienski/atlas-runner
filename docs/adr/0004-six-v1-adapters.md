# ADR-0004: Ship six built-in adapters at v1.0, defer four to v1.x

**Status:** Accepted
**Date:** 2026-05-19
**Locked decision:** Q11 in [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md)

## Context

The adapter interface is the line where convention-specific knowledge lives. Each prompt convention (raw markdown, YAML chain spec, `.prompts/` directory, create-meta-prompts artifact, stdin, Anneal plan, Ralph loop, oh-my-claudecode autopilot, kiro, spec-kit, DAG spec) is one adapter. The PRD listed ten candidate adapters across §3.3 and §5; the decision was which to ship at v1.0 versus defer.

The ten candidates split along two axes: stability of the upstream convention, and presence in the existing WithAgents universe.

| Adapter | Convention stability | In WithAgents? |
|---|---|---|
| raw-prompt-file | Stable (any text file) | n/a (universal) |
| chain-spec | Stable (Atlas-Runner-native; see ADR-0003) | Yes |
| withagents-prompts | Stable (`.prompts/N-topic-purpose/`) | Yes |
| create-meta-prompts | Stable (`anthropic-skills:create-meta-prompts`) | Yes |
| stdin | Stable (universal escape hatch) | n/a |
| anneal | Stable enough (per Q14 lock; schema follow-up tracked) | Yes |
| ralph-loop | Evolving (Ralph spec actively shifting) | No |
| oh-my-claudecode-autopilot | Evolving (OMC config under refactor) | No |
| kiro | External; less stable | No |
| spec-kit | External; less stable | No |

## Decision

**Six built-in adapters at v1.0:**

1. `raw-prompt-file` — any markdown / plain text / YAML-frontmatter file as a single-shot prompt
2. `chain-spec` — the declarative YAML chain format
3. `withagents-prompts` — the `.prompts/<N>-<topic>-<purpose>/` directory convention
4. `create-meta-prompts` — output of the `anthropic-skills:create-meta-prompts` skill
5. `stdin` — piped input (single prompt or chain spec)
6. `anneal` — Anneal plan directory ingestion

**Four deferred to v1.x (post-cutover):**

- `ralph-loop`
- `oh-my-claudecode-autopilot`
- `kiro`
- `spec-kit`

The deferred adapters are tracked under follow-up items RALPH-001 (v1.1), OMC-001 (v1.x, sequenced after RALPH-001), and similar items for kiro and spec-kit that will be filed when those conventions stabilize.

## Consequences

Benefits:

- The v1.0 ship list covers the universal cases (raw, stdin), the WithAgents-product integration story (anneal, chain-spec, withagents-prompts, create-meta-prompts), and leaves room for the community to file or contribute adapters for the deferred conventions.
- Each v1.0 adapter targets a convention that already exists and is stable. No v1.0 adapter is forced to track an upstream still in active redesign.
- The adapter interface is documented as a public protocol (follow-up ADAPTER-002). Third-party adapters can register without modifying core.

Costs:

- Users on the deferred conventions (Ralph, OMC autopilot, kiro, spec-kit) cannot use Atlas Runner natively at v1.0. They can fall back to the `raw-prompt-file` or `stdin` adapter with a bash wrapper, but that loses the convention-aware gate logic.
- Six adapters is a non-trivial v1.0 implementation surface. Each adapter needs conformance tests (per ADAPTER-001) before v1.0 ship.
- The deferred-adapters footprint creates expectation: users will ask when each lands. The follow-up registry tracks the sequencing.

The decision can be revisited at v1.1. If a deferred convention stabilizes faster than expected, its adapter can be promoted into the v1.1 ship list without breaking the adapter interface.

## Cross-references

- Locked decision: [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md) §Q11
- Follow-up work: ADAPTER-001 (build the six v1.0 adapters), ADAPTER-002 (publish adapter protocol), RALPH-001, OMC-001
- PRD context: [`../../PRD.md`](../../PRD.md) §5, §13.5, §17, §18
- Adapter contract: [`../adapter-interface.md`](../adapter-interface.md)
- Related ADRs: [0003-yaml-chain-spec.md](0003-yaml-chain-spec.md), [0010-anneal-integration.md](0010-anneal-integration.md)
