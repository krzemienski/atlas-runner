# ADR-0003: YAML chain spec, native dialect, intentionally minimal

**Status:** Accepted
**Date:** 2026-05-19
**Locked decisions:** Q6 + Q12 in [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md)

## Context

The v0 in-repo runner had no declarative chain format. The brand-voice 4-prompt chain was orchestrated by a bespoke 275-line bash wrapper (`run-brand-voice-chain.sh`) that hard-coded the step list, the gate logic, and the phase split. Every new chain meant another bespoke wrapper — five wrappers across five projects, each diverging from the others.

The PRD identified four candidate formats for the declarative chain spec:

| Format | Pros | Cons |
|---|---|---|
| YAML, native dialect | Familiar from frontmatter, ValidationForge config, plan files; diffable; reviewable | Whitespace sensitivity; YAML 1.1 vs 1.2 ambiguity in some tools |
| TOML | Less ambiguous than YAML; type-explicit | Adds a second format alongside markdown frontmatter (YAML); context-switch tax |
| JSON | Universal; tool support everywhere | Verbose; no comments; bad for human editing of multi-step specs |
| Workflow YAML (GitHub Actions / Tekton / Argo) | Existing tooling | CI-orchestrator concerns (matrix builds, container images, artifact passing, conditional branching) that do not map to prompt chains |

The second question (Q12) was whether to inherit a chain-spec dialect from an existing CI orchestrator or build a minimal native one.

## Decision

The chain spec is **YAML**, in an **Atlas-Runner-native dialect**, intentionally minimal. Inspired by — not derived from — GitHub Actions workflow YAML, Tekton, and Argo. The schema covers exactly four concepts:

1. An ordered list of steps
2. Optional inter-step gates
3. Optional adapter override per step
4. Optional shared defaults (`default_max_turns`, `default_model`, `default_permission_mode`)

Concepts that intentionally do not appear in the spec at v1.0:

- Matrix builds (mapped onto multiple chain spec files instead)
- Container image selection (out of scope — Atlas Runner runs `claude -p` locally)
- Artifact passing between steps (steps share the project directory; outputs are files)
- Conditional branching (deferred to v2.0 DAG executor — see ADR-0009)
- Loop directives (deferred to v2.0; v1.0 ships Ralph as an adapter — see PRD §3.3)

Three canonical examples ship in `examples/chain-spec/`: `single-shot.yaml`, `sequential-4-step.yaml`, `with-conditional-gate.yaml`. The dialect reference lives in [`../chain-spec.md`](../chain-spec.md).

## Consequences

Benefits:

- One format across the WithAgents universe. Frontmatter is YAML, ValidationForge config is YAML, plan files are YAML — chain specs follow.
- Diffability and reviewability. Multi-step chain specs change as the chain evolves; YAML diffs read well in PR review.
- Minimal schema means low learning cost. A new user can author a working chain spec from one example.
- Native dialect means no inherited orchestrator baggage. The four concepts in the spec map directly onto the runtime; there is no impedance mismatch.

Costs:

- YAML whitespace sensitivity will produce occasional bad-indent surprises for new authors. The JSON Schema artifact (follow-up SPEC-001) will mitigate by enabling editor validation.
- Native dialect means the spec cannot be lifted verbatim into a CI orchestrator without translation. Authors who want to run their chain inside GitHub Actions need a wrapper.
- The minimal schema will need disciplined gatekeeping over time. Every requested feature ("can I add a retry block?", "can I add a matrix?") is a tradeoff against the simplicity that makes the format teachable.

The follow-up work items SPEC-001 (publish a JSON Schema for editor validation) and SPEC-002 (write the dialect doc) are tracked in `DECISIONS-LOCKED.md`.

## Cross-references

- Locked decisions: [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md) §Q6, §Q12
- Follow-up work: SPEC-001, SPEC-002
- PRD context: [`../../PRD.md`](../../PRD.md) §10.5, §11, §22
- Spec reference: [`../chain-spec.md`](../chain-spec.md)
- Related ADR: [0009-stay-in-core-dag.md](0009-stay-in-core-dag.md) — DAG executor stays in core when it lands
