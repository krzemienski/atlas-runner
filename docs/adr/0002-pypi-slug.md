# ADR-0002: Reserve `atlas-runner` on pypi with documented fallback chain

**Status:** Accepted
**Date:** 2026-05-19
**Locked decision:** Q2 in [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md)

## Context

The product ships as a pypi package per ADR-0001. The slug had to be chosen before the v1.1 publish, but pypi name squatting and existing prior art on common namespaces meant the primary slug could be unavailable when publish time arrived. Without a documented fallback, a single rejection at publish would force a hurried renaming decision under time pressure.

Three candidate slugs surfaced during PRD review:

| Slug | Pros | Cons |
|---|---|---|
| `atlas-runner` | Matches the wordmark, the CLI binary, the eventual subdomain | May be taken on pypi at publish time |
| `wa-atlas-runner` | Matches the `wa-` brand-owned namespace already used by `wa-mono` and `wa-display` in DESIGN.md | Less discoverable, requires search refinement |
| `atlas-runner-cli` | CLI-emphasis variant | Misleads about the Python surface |
| `atlas-prompt-runner` | Descriptive | Loses the wordmark anchor |

## Decision

Primary slug is `atlas-runner`. The fallback chain, in order, if the primary is unavailable at publish:

1. `wa-atlas-runner` — aligns with the existing `wa-` brand-owned prefix from DESIGN.md
2. `atlas-runner-cli` — CLI-emphasis variant
3. `atlas-prompt-runner` — descriptive last resort

The CLI binary, Python import path (`atlas_runner`), and prose wordmark do not change regardless of which slug wins. Only the pypi distribution name shifts.

## Consequences

Benefits:

- The publish step is unblocked. If `atlas-runner` is available, the slug matches everything else cleanly. If it is not, the fallback is pre-decided and the install instructions in README.md, INSTALL.md, and CHANGELOG.md need a single targeted edit instead of a rushed renaming decision.
- The `wa-` prefix fallback aligns with the existing design-system convention, so users who encounter `wa-atlas-runner` recognize it as brand-owned.

Costs:

- Three slugs in the fallback chain means three potential install commands documentation has to track. The contributing guide and install doc both reference `pip install atlas-runner`; if the fallback is taken, those references migrate.
- Squatting risk grows with publish delay. The longer v1.1 takes to ship, the higher the chance of someone registering `atlas-runner` for an unrelated project.

The follow-up work item PYPI-001 (in `DECISIONS-LOCKED.md`) tracks the pre-publish availability check.

## Cross-references

- Locked decision: [`../../DECISIONS-LOCKED.md`](../../DECISIONS-LOCKED.md) §Q2
- Follow-up work: PYPI-001
- PRD context: [`../../PRD.md`](../../PRD.md) §13, §14
- Related ADR: [0001-name-atlas-runner.md](0001-name-atlas-runner.md), [0008-cli-command-form.md](0008-cli-command-form.md)
