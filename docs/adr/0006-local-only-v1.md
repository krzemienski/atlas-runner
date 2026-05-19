# ADR-0006: Local-only in v1.0 — no hosted mode, no remote telemetry

**Status:** Accepted
**Date:** 2026-05-19
**Locked decisions:** Q10 + S1 in [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md)

## Context

Two related questions surfaced during PRD review. Both touch the same surface — what data leaves the user's machine when Atlas Runner runs.

**Q10 — Hosted mode.** Should v1.0 ship an `atlas-runner serve` mode that exposes the runner over HTTP, so a user can fire a chain from one machine and have it execute on a remote host? The pattern is useful for unattended jobs and shared ops environments. It also opens a meaningful attack surface — auth, multi-tenancy, log-leakage risk, network exposure of the `claude` invocation path.

**S1 — Telemetry endpoint.** Should the runner phone home with anonymized run counts, exit codes, or error patterns? The data would be useful for sizing maintenance effort and prioritizing adapter work. It is also user data being shipped off-host without explicit opt-in.

Both questions had pressure to ship something in v1.0. The opposing pressure was the v1.0 surface-area budget — every additional surface is something to secure, document, and support.

## Decision

**Local-only at v1.0. No hosted mode. No remote telemetry.**

Specifically:

| Surface | v1.0 position |
|---|---|
| Hosted HTTP API | Not shipped. Deferred to v2.x. Will require a separate PRD addendum, its own threat model, and an opt-in story before it can ship. |
| Remote telemetry | Not shipped. All logs stay local. The 8 log layers already produce a complete audit trail; users can ship logs into their own observability stack if they want. |
| Phone-home version check | Not shipped. `claude --version` is upstream; Atlas Runner version is `atlas-runner --version`. |
| Crash reporting | Not shipped. Exit codes + the `.errors.log` layer carry the same information. |

The `atlas-runner serve` PRD entry from §5.3 (NH-06) moves from "out of v1.0 scope" to "v2.x with its own security review."

## Consequences

Benefits:

- The v1.0 attack surface is the local filesystem, the `claude` CLI, and the prompt files the user feeds in. Nothing more. Security review is correspondingly small.
- The non-goal "Atlas Runner does not phone home" is enforceable by code review and grep — there is no networking module to misuse.
- Users in air-gapped environments can install and run without a deny-list rule. Enterprise platform engineers (per PRD §4.3) can defend the runner in a security review without negotiating telemetry exceptions.

Costs:

- Hosted mode is a real user need for some workflows (CI orchestration, shared ops boxes). Those users have to wait for v2.x or run Atlas Runner via SSH + tmux.
- The maintainer has no data on adoption, error rates, or adapter usage frequency. Prioritization for v1.x adapter work relies on issues and discussions rather than usage telemetry.
- If telemetry is added later, it must be opt-in and arrive with its own threat model. The decision does not reserve a telemetry endpoint slot — the v1.0 product manifestly does not phone home, and adding one later is a contract change.

The follow-up registry tracks no v1.0 items against this ADR. The decision can be revisited at v2.x with a separate proposal.

## Cross-references

- Locked decisions: [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md) §Q10, §S1
- PRD context: [`../../PRD.md`](../../PRD.md) §3.4, §5.3 (NH-06), §15, §16
- Security model: [`../security-model.md`](../security-model.md)
- Related ADR: [0007-tier-1-launch.md](0007-tier-1-launch.md) — same surface-area discipline applied to the catalog tier
