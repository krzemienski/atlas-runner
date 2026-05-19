# Atlas Runner — Decisions locked

**Date:** 2026-05-19
**Author:** Nick Krzemienski (delegated to assistant — "you choose for everything")
**Companion to:** [`PRD.md`](PRD.md) v2.0.0-draft + [`PRD-SUMMARY.md`](PRD-SUMMARY.md)
**Status:** All 14 open questions in PRD §19 + PRD-SUMMARY §"Open questions" RESOLVED. Plus 6 secondary items (license, accent, telemetry, CLI form, subdomain, cutover discipline) locked.

This addendum supersedes the open-question state in PRD §19 and PRD-SUMMARY. The PRD body still carries the question text for audit purposes; this file is the authoritative resolution layer.

---

## How to read this file

Every decision below has four lines: **Lock**, **Reason**, **Applies to PRD section(s)**, **Follow-up work (if any)**. If a follow-up is listed, it is enumerated at the bottom of this file under "Follow-up work registry."

---

## Q1 — Final name + intentional Atlas overlap

**Lock:** Canonical wordmark is **Atlas Runner** (two words, TitleCase). The overlap with the Atlas agent inside Anneal is intentional and load-bearing — Atlas (the agent) writes plans; Atlas Runner (the product) runs plans. Two surfaces, one semantic family. Rejected candidates Helmsman, Conduit, Steerage, Foreman, Cascade stay listed in PRD §7 for audit.

**Reason:** Atlas Runner extends an already-canonical name in the brand universe (per `posts/post-19-anneal/post.md`, where Atlas is the agent that "writes the executable artifact: phases, file paths, success criteria, validation gates"). The composition story Plan → build → validate → consensus → ship is reinforced when the executor wears the name of the plan-writer. The disambiguation pattern (Atlas-the-agent vs Atlas-Runner-the-product) is already documented in PRD §7.3, §22 glossary, and AC-24.

**Applies to PRD section(s):** §1, §7, §22.
**Follow-up work:** None.

---

## Q2 — pypi slug

**Lock:** `atlas-runner` primary. Fallback order if unavailable at publish time:
1. `wa-atlas-runner` (matches existing `wa-` token prefix from DESIGN.md — `wa-mono`, `wa-display` — reads as brand-owned namespace)
2. `atlas-runner-cli` (CLI-emphasis variant)
3. `atlas-prompt-runner` (descriptive last resort)

**Reason:** `atlas-runner` is the discoverable form. The `wa-` prefix fallback aligns with the design-system convention already in production. Both stay TitleCase-friendly for prose ("Atlas Runner").

**Applies to PRD section(s):** §13, §14, §22.
**Follow-up work:** PYPI-001 (verify slug availability at publish time; fall back if needed).

---

## Q3 — Series post slot

**Lock:** **Dedicated `post-34-atlas-runner`**. The series currently runs through `post-33-orbit`. Post-34 documents the productization story of the in-repo headless runner pattern. This is an explicit series extension per `posts/AGENTS.md` "Series extension" anti-pattern note (which requires user approval — given).

**Reason:** Atlas Runner is a product launch, not a feature note. Folding it into an existing post would dilute both. The series has shown it can extend (post-19 anneal, post-20 crucible, post-30-32 reliability/economics, post-33-orbit) when each post represents a discrete product or pattern.

**Applies to PRD section(s):** §17 (AC-NN — see follow-up), §18 (milestone alignment with post launch), §22 (cross-reference).
**Follow-up work:**
- POST-001: scaffold `posts/post-34-atlas-runner/` directory + `post.md` frontmatter (use post-33-orbit as the template — same shape, same fields, `series_number: '34'`, `series_total: '34'`).
- POST-002: bump `series_total: '33'` → `series_total: '34'` across all existing posts (post-01..post-33) via `sed`. Per locked decision #3, `series_total` is a schema field and never surfaces as bounded count in prose — so this is a safe schema migration. Mirror into `site/posts/` per `docs/canonical-topology.md §7a` workflow.
- POST-003: regenerate `posts/INDEX.md` if it exists.

---

## Q4 — Tier at launch

**Lock:** **Tier-1 apex** (`withagents.dev/products/atlas-runner`) at v1.0. Tier-2 promotion to `atlas-runner.withagents.dev` triggered by EITHER (a) docs exceeding 15 pages per `docs/product-topology.md §4` promotion rule, OR (b) an interactive CLI sandbox demo materializing, OR (c) the v1.1 repo extraction cutover landing — whichever comes first.

**Reason:** v1.0 docs are unlikely to exceed 15 pages immediately (the existing in-repo scripts plus an adapter contract fit comfortably under that ceiling). Tier-1 keeps the discovery surface on the apex catalog. Tier-2 becomes natural once the product has its own repo (v1.1) and the docs tree expands.

**Applies to PRD section(s):** §14 distribution.
**Follow-up work:** None at v1.0. At v1.1 cutover, evaluate the three promotion triggers.

---

## Q5 — Per-product accent (Tier-2 promotion only)

**Lock:** **Deep teal `#0ea5b7`** as the Atlas Runner Tier-2 accent. Defer formal sanctioning to the Tier-2 promotion PR — update `docs/product-topology.md §6` (per-product accent table) at that point, not before.

**Reason:** Teal sits between cyan and green in the brand palette. It complements the existing cyan accents (Cyan Aurora `#5EE6F2`, INFO `#5EE6F2`, VFdocs cyan) without collision. The hue also reads as compass/navigation, which fits the runtime-cockpit metaphor and aligns with the "Cockpit, not poster" stance from DESIGN.md §6. The graphite candidate (`#4b5563`) was rejected as too close to existing Mist Caption (`#94a3b8`) territory.

**Applies to PRD section(s):** §13.6 (theming), §22 glossary.
**Follow-up work:** ACCENT-001 (add row to `docs/product-topology.md §6` only at Tier-2 promotion — not during in-repo v1.0 development).

---

## Q6 — Chain spec format

**Lock:** **YAML**. Atlas-Runner-native dialect, intentionally minimal. Not derived from GitHub Actions workflow YAML, Tekton, or Argo — those carry CI-orchestrator baggage that does not map to prompt chains.

**Reason:** YAML is the de-facto format across the WithAgents universe (frontmatter, `validationforge/config/*`, plan files). Diffability and reviewability matter for chain spec evolution. TOML was rejected on familiarity grounds (markdown frontmatter is already YAML; a single format reduces context-switching). JSON was rejected as too verbose for human-edited chain specs.

**Applies to PRD section(s):** §10 shell API, §10.5 chain spec format, §11 Python API (`Chain.from_yaml(...)`).
**Follow-up work:** SPEC-001 (publish the chain-spec schema as a JSON Schema artifact alongside the YAML in v1.0 — enables editor validation).

---

## Q7 — Ralph-loop mode in v1.0

**Lock:** **Adapter-only in v1.0**. The `ralph-loop` adapter ingests Ralph's prompt-and-state convention and runs the loop through Atlas Runner's standard step-and-gate machinery. A first-class `loop:` directive in chain spec deferred to v2.0 (paired with DAG executor).

**Reason:** Ralph is an established convention; an adapter is the right surface. Building a native loop directive before v1.1 risks coupling core to a specific loop semantics. v2.0 with DAG already requires loop reasoning — fold first-class loops into that.

**Applies to PRD section(s):** §3.3 input shapes, §5 features (move from MUST-HAVE to NICE-TO-HAVE v1.x), §6 architecture, §18 milestones.
**Follow-up work:** None for v1.0. RALPH-001 (build `adapters/ralph-loop.py` in v1.1 alongside the v1.1 cutover).

---

## Q8 — OMC integration

**Lock:** **v1.x as an adapter**. Built `adapters/oh-my-claudecode-autopilot.py` after v1.1 repo extraction stabilizes. Not in v1.0 ship list.

**Reason:** OMC autopilot is one possible upstream caller of Atlas Runner — not the other way around. Building the adapter prematurely couples to OMC's specific autopilot config shape. Defer until OMC convention stabilizes.

**Applies to PRD section(s):** §3.3, §5.3, §18, §22 glossary.
**Follow-up work:** OMC-001 (build `adapters/oh-my-claudecode-autopilot.py` in v1.x; sequence after RALPH-001).

---

## Q9 — License

**Lock:** **MIT**. Matches WithAgents product convention (ValidationForge, Anneal, Multi-Agent Consensus).

**Reason:** MIT is the brand default. No reason to deviate for an infrastructure runtime — the value is in the abstraction, not in license terms.

**Applies to PRD section(s):** §14, §22.
**Follow-up work:** LICENSE-001 (add `LICENSE` file to the v0.1 in-repo bootstrap and to the v1.1 standalone repo).

---

## Q10 — Hosted `atlas-runner serve` mode

**Lock:** **Local-only for v1.0**. Hosted/remote mode (HTTP API in front of the runner) deferred to v2.x. If revived, requires (a) its own security-review pass, (b) a separate hosted-mode PRD addendum, (c) explicit threat model.

**Reason:** Hosted mode introduces network attack surface, auth, multi-tenancy, log-leakage risk. None of that is required to ship the local runtime value. Defer and keep v1.0 surface area small.

**Applies to PRD section(s):** §3.4 non-goals (move "Not a hosted service" from v1.0 non-goal to v2.x deferred), §16 security model.
**Follow-up work:** None for v1.0.

---

## Q11 — Adapter ship list v1.0 vs v1.x

**Lock:** **Six built-in adapters at v1.0:**
1. `raw-prompt-file` — any markdown / plain text / YAML-frontmatter file as a single-shot prompt
2. `chain-spec` — declarative YAML chain (the canonical multi-step format)
3. `withagents-prompts` — `.prompts/{N}-{topic}-{purpose}/` convention from `anthropic-skills:create-meta-prompts`
4. `create-meta-prompts` — direct ingestion of the create-meta-prompts skill output
5. `stdin` — piped input (single prompt or chain spec)
6. `anneal` — Anneal plan directory ingestion (`anneal-{variant}-{run-id}-{topic}/` shape)

**Deferred to v1.x (post-cutover):** `ralph-loop`, `oh-my-claudecode-autopilot`, `kiro`, `spec-kit`.

**Reason:** The six v1.0 adapters cover (a) the most common in-repo conventions, (b) the WithAgents-product integration story (anneal), and (c) the universal escape hatches (raw + stdin). Deferred adapters target conventions whose API surfaces are themselves evolving.

**Applies to PRD section(s):** §5 features, §13.5 adapters table, §17 acceptance criteria (AC for each adapter), §18 milestones.
**Follow-up work:**
- ADAPTER-001: build the six v1.0 adapters with conformance tests
- ADAPTER-002: publish the adapter interface as a documented Python protocol so third-party adapter packages can register

---

## Q12 — Chain spec format inheritance

**Lock:** **Atlas-Runner-native, intentionally minimal.** Spec inspired by — not derived from — GitHub Actions workflow YAML / Tekton / Argo. Keep the spec deliberately simple: an ordered list of steps, optional gates between steps, optional adapter override per step.

**Reason:** Existing CI-orchestrator formats carry concerns (matrix builds, container images, artifact passing, conditional branching) that do not map cleanly onto prompt chains. A minimal native spec is easier to learn, easier to evolve, and easier to map onto adapters.

**Applies to PRD section(s):** §10.5 chain spec, §22 glossary.
**Follow-up work:** SPEC-002 (write the chain-spec dialect doc as part of v1.0 docs — include 3 canonical examples: single shot, sequential 4-step chain, conditional gate).

---

## Q13 — DAG executor packaging

**Lock:** **Stay in core.** When the DAG executor lands in v2.0, it's a natural extension of the existing Step list — parallel branches are still made of steps. Splitting into a separate package would force users to install two things for one capability.

**Reason:** Cohesion over isolation here. Core stays opinionated and self-contained. The adapter interface is the splitting line, not the executor.

**Applies to PRD section(s):** §6 architecture, §10.6 DAG preview, §18 v2.0 milestone.
**Follow-up work:** DAG-001 (deferred to v2.0).

---

## Q14 — Anneal integration shape

**Lock:** **Both paths.** First-class `atlas-runner --from-anneal <plan-dir>` flag (SH-09 in PRD §10) AND the `anneal` adapter (Q11). The flag is a CLI-ergonomics shortcut; the adapter is the underlying mechanism reachable from chain specs and Python API.

**Reason:** Anneal-plan execution is the strongest demonstration of the Atlas-vs-Atlas-Runner composition. The CLI flag makes the one-line demo possible (`atlas-runner --from-anneal ~/Desktop/anneal-runs/temper-260422-productize-anneal/`); the adapter makes it composable in larger chains (where an Anneal plan is one phase among many).

**Applies to PRD section(s):** §8 composition story, §10 shell API (SH-09), §11 Python API (`Chain.from_anneal()` classmethod), §13.5 adapters table.
**Follow-up work:** ANNEAL-001 (concrete schema for what an "Anneal plan directory" contains — canonical files, optional files, validation rules — published as part of the `anneal` adapter contract).

---

## Secondary locks (PRD-flagged items beyond Q1–Q14)

### S1 — Telemetry endpoint

**Lock:** **No remote telemetry in v1.0.** All logs stay local (the 8 log layers already produce a complete trail). Opt-in remote telemetry deferred to v1.x as a separate proposal; needs its own privacy review.

**Reason:** Eliminates the SH-08 "TBD endpoint" gap. Local-first ships clean. Telemetry, if revived, comes with its own threat model and opt-in story.

**Applies to PRD section(s):** §15 telemetry + privacy.
**Follow-up work:** None for v1.0.

### S2 — CLI command form

**Lock:** **`atlas-runner`** (long form with hyphen). Short alias `atlas` rejected to avoid collision with the Atlas agent inside Anneal (would be ambiguous in Claude Code skill registry and CLI-completion).

**Reason:** Disambiguation matters more than ergonomics here. The hyphen also matches the pypi slug and the eventual subdomain.

**Applies to PRD section(s):** §10 shell API, §13 plugin manifest.
**Follow-up work:** None.

### S3 — Subdomain on Tier-2 promotion

**Lock:** **`atlas-runner.withagents.dev`** (with hyphen). Reservation added to `docs/product-topology.md §4` only at Tier-2 promotion time, not during in-repo v1.0 development.

**Reason:** Subdomain matches CLI command form and pypi slug. Single hyphenated brand surface across all distribution channels.

**Applies to PRD section(s):** §14 distribution.
**Follow-up work:** SUBDOMAIN-001 (reserve `atlas-runner.withagents.dev` at Tier-2 promotion PR).

### S4 — Repo cutover discipline (v1.1)

**Lock:** At the v1.1 repo extraction cutover, the in-repo `tools/atlas-runner/` directory moves to `.archive/extracted-products/atlas-runner-pre-v1.1/` per `docs/canonical-topology.md §5d` archive rule. The move is logged in `.archive/MANIFEST.md` (tab-separated: `mv\ttools/atlas-runner/\t.archive/extracted-products/atlas-runner-pre-v1.1/\tYYYY-MM-DD`). 30-day grace before hard delete.

**Reason:** Honors the existing archive discipline. Provides a recovery window if the standalone repo has unforeseen issues.

**Applies to PRD section(s):** §14.4 repo extraction milestone, §18 milestones.
**Follow-up work:** CUTOVER-001 (write the cutover plan as a separate ADR or plan document under `plans/` at v1.0 ship time, before the v1.1 PR opens).

### S5 — Brand cross-link in CLAUDE.md

**Lock:** Add `atlas-runner` to the companion-repos table in `CLAUDE.md` once v1.0 ships. Until then, the PRD path itself (`plans/260519-atlas-runner-prd/PRD.md`) is the canonical reference.

**Reason:** CLAUDE.md is the entry point for any session in this repo. Once the product ships, its presence in that table is the discovery surface for future Claude sessions.

**Applies to PRD section(s):** §22, §23.
**Follow-up work:** README-001 (CLAUDE.md companion-repos row added in the v1.0 ship PR).

### S6 — Brand voice slogan scope-lock

**Lock:** No new product slogan for Atlas Runner at v1.0. The umbrella "Evidence or it didn't happen" remains the brand line; per-product slogans are scope-locked to the existing five (ValidationForge, Anneal, Crucible, Multi-Agent Consensus, Operator Console). Atlas Runner can use the umbrella slogan once per long-form piece, no more.

**Reason:** Per `.claude/brand-voice-guidelines.md` §10 Q6, slogans are scope-locked. Adding a sixth product slogan dilutes the existing five. Atlas Runner positions through its composition story ("Plan → build → validate → consensus → ship — Atlas Runner is the runtime underneath all of them"), not through a new slogan.

**Applies to PRD section(s):** §1 exec summary, §8 composition story.
**Follow-up work:** None.

---

## Follow-up work registry (12 items)

Consolidated for tracking. Each item is a discrete change, mostly small. None block v1.0 development start.

| ID | Description | When | Scope |
|---|---|---|---|
| PYPI-001 | Verify `atlas-runner` available on pypi at publish; fall back to `wa-atlas-runner` if not | Pre-v1.1 publish | Single check + update PRD §13 if fallback used |
| POST-001 | Scaffold `posts/post-34-atlas-runner/` directory + `post.md` frontmatter | Before v1.0 ship | New post directory, one file |
| POST-002 | Migrate `series_total: '33'` → `'34'` across all existing posts (post-01..post-33). Mirror into `site/posts/` per canonical-topology §7a | Concurrent with POST-001 | 33 root files + 33 submodule mirrors |
| POST-003 | Regenerate `posts/INDEX.md` if it exists | After POST-001/002 | Single file |
| ACCENT-001 | Add row to `docs/product-topology.md §6` per-product accent table | At Tier-2 promotion PR | Single doc edit |
| SPEC-001 | Publish chain-spec JSON Schema artifact alongside YAML in v1.0 | v0.5–v1.0 | Schema file + 3 example specs |
| SPEC-002 | Write chain-spec dialect doc with 3 canonical examples | v0.5–v1.0 | Single doc |
| RALPH-001 | Build `adapters/ralph-loop.py` | v1.1 (post-cutover) | Single adapter file + conformance test |
| OMC-001 | Build `adapters/oh-my-claudecode-autopilot.py` | v1.x (sequenced after RALPH-001) | Single adapter file + conformance test |
| ANNEAL-001 | Document `anneal` adapter contract (canonical files in an Anneal plan dir, optional files, validation rules) | v0.5–v1.0 | Single doc |
| CUTOVER-001 | Write the v1.1 repo-extraction plan as a separate ADR or plan doc | Before v1.1 PR | Single plan doc |
| README-001 | Add `atlas-runner` row to `CLAUDE.md` companion-repos table | In the v1.0 ship PR | Single edit |
| LICENSE-001 | Add `LICENSE` (MIT) to v0.1 in-repo bootstrap AND v1.1 standalone repo | At v0.1 and v1.1 | Single file each |
| SUBDOMAIN-001 | Reserve `atlas-runner.withagents.dev` at Tier-2 promotion PR | At Tier-2 promotion | DNS + product-topology.md §4 edit |
| ADAPTER-001 | Build the six v1.0 adapters with conformance tests | v0.5–v1.0 | Six adapter files + tests |
| ADAPTER-002 | Publish adapter interface as documented Python protocol | v1.0 | One protocol module + doc |
| DAG-001 | Build DAG executor in core | v2.0 (deferred) | Significant — separate plan |

---

## What changes in the PRD body

The PRD §19 open-questions block can stay as historical record, but the `<open_questions>` block can be revised to point here:

```xml
<open_questions>
All 14 questions and 6 secondary items resolved 2026-05-19 in DECISIONS-LOCKED.md.
See plans/260519-atlas-runner-prd/DECISIONS-LOCKED.md for canonical answers.
</open_questions>
```

PRD-SUMMARY's open-questions block updates the same way.

The PRD body itself does NOT need surgical re-edit; this addendum is the authoritative resolution. The PRD remains the spec; this file is the lock layer. If a future stakeholder reviews the PRD, they read the spec first, then this file for the answers to "what did we decide on the open items."

---

## Implementation gate (what unblocks v0.1)

With all 14 questions locked, v0.1 development can begin. The unblocked work:

1. Scaffold `tools/atlas-runner/` directory in this repo (`core/`, `adapters/`, `cli/`, `tui/`, `python/`)
2. Port `scripts/headless/run-claude.sh` semantics into `core/runner.py` + `cli/atlas-runner` (the bash entry point)
3. Port `scripts/headless/claude_viz.py` into `tui/`
4. Define the chain spec YAML dialect (SPEC-001, SPEC-002)
5. Implement the six v1.0 adapters (ADAPTER-001, ANNEAL-001)
6. Wire the Python Agent SDK composition surface
7. Write the plugin manifest (`tools/atlas-runner/.claude-plugin/plugin.json`)
8. Functional validation per ValidationForge Iron Rules (no mocks, evidence required)

v0.1 ships when the in-repo runner reaches feature parity with the existing `scripts/headless/` pattern. v1.0 ships when adapters + Python SDK + plugin manifest land. v1.1 cuts over to the standalone repo.

---

## Cross-references

- Full PRD: [`PRD.md`](PRD.md)
- One-pager: [`PRD-SUMMARY.md`](PRD-SUMMARY.md)
- In-repo v0 stack: [`../../scripts/headless/run-claude.sh`](../../scripts/headless/run-claude.sh), [`../../scripts/headless/claude_viz.py`](../../scripts/headless/claude_viz.py), [`../../scripts/headless/run-brand-voice-chain.sh`](../../scripts/headless/run-brand-voice-chain.sh)
- Atlas agent in Anneal (the disambiguation source): [`../../posts/post-19-anneal/post.md`](../../posts/post-19-anneal/post.md)
- Brand voice canon: [`../../.claude/brand-voice-guidelines.md`](../../.claude/brand-voice-guidelines.md)
- Product schema + accents: [`../../docs/product-topology.md`](../../docs/product-topology.md)
- Repo topology: [`../../docs/canonical-topology.md`](../../docs/canonical-topology.md)
- Archive discipline: [`../../docs/canonical-topology.md`](../../docs/canonical-topology.md) §5d

---

*All decisions locked. Atlas Runner v0.1 development unblocked. Evidence or it didn't happen.*
