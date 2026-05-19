# Prompt 006 — Draft PR for brand-voice v1.2 application

<purpose>Do</purpose>
<topic>pr-draft-brand-voice-v1.2</topic>
<chain_position>2 of 4 in the brand-voice-v1.2 application chain</chain_position>
<depends_on>@.prompts/005-voice-gates-current-edits-do/gate-report.md (gates must PASS)</depends_on>
<expected_runtime>3–6 minutes</expected_runtime>

---

## Objective

Draft a complete, PR-ready package for the brand-voice v1.2 application — covering all 13 root files + 9 submodule files modified during the 2026-05-19 session. Produce: (a) PR description body, (b) superproject commit message, (c) submodule commit message, (d) submodule pin-bump commit message, (e) deploy checklist with the three-way SHA invariant verification step. This prompt does NOT execute commits or push — it produces the artifacts so the user can run them via their normal PR workflow.

## Why a separate PR for this work

This PR is **brand-voice resolution + locked-decision-#3 application** as one logical change, per `CONTRIBUTING.md` "One logical change per PR." The comprehensive sweep (prompts 007 + 008) will be a SECOND PR after this one merges. This split keeps both PRs reviewable and surgical.

## Context (anchor files)

- @.claude/brand-voice-guidelines.md — the new canonical guidelines (v1.2) being added to the repo
- @plans/260519-brand-discovery/discovery-report.md — discovery report being persisted in this PR
- @plans/260503-1232-platform-foundation/plan.md — source of locked decision #3 (cited in PR description)
- @CONTRIBUTING.md — PR gate requirements (Lint, Build, VF, Code Review, Evidence)
- @docs/canonical-topology.md — §7a submodule strategy + three-way SHA invariant
- @.prompts/005-voice-gates-current-edits-do/gate-report.md — gate PASS evidence to cite in PR
- @.prompts/005-voice-gates-current-edits-do/SUMMARY.md — one-liner verdict

## Requirements

### R-1 — Identify the precise files in scope

Run `git status --short` from the superproject root AND `cd site && git status --short` from the submodule. Capture exact paths. Expected:

**Superproject root — 13 modified + 2 new:**
```
M  .gitignore
M  README.md
M  CONTRIBUTING.md
M  posts/AGENTS.md
M  posts/post-01-series-launch/post.md
M  posts/post-09-code-tales/post.md
M  posts/post-18-sdk-vs-cli/post.md
M  posts/post-20-crucible/social/linkedin-article.md
M  posts/post-20-crucible/social/linkedin.md
M  posts/post-20-crucible/social/newsletter.md
M  posts/post-25-docs-for-non-human-readers/post.md
M  posts/post-25-docs-for-non-human-readers/social/linkedin-article.md
M  posts/post-28-ai-pattern-detector/post.md
M  site                                              # submodule pin will move
?? .claude/brand-voice-guidelines.md                 # new tracked file
?? plans/260519-brand-discovery/discovery-report.md  # new tracked file
```

**Submodule (site/) — 9 modified:**
```
M  posts/AGENTS.md
M  posts/post-01-series-launch/post.md
M  posts/post-09-code-tales/post.md
M  posts/post-18-sdk-vs-cli/post.md
M  posts/post-20-crucible/social/linkedin-article.md
M  posts/post-20-crucible/social/linkedin.md
M  posts/post-20-crucible/social/newsletter.md
M  posts/post-25-docs-for-non-human-readers/post.md
M  posts/post-25-docs-for-non-human-readers/social/linkedin-article.md
M  posts/post-28-ai-pattern-detector/post.md
```

If the actual `git status` differs (e.g., a stale `?? --output` file, untracked audit-evidence dirs), document and exclude unrelated entries from the PR.

### R-2 — Write the submodule commit message

Per `CONTRIBUTING.md` Conventional Commits + the §6.5 Scenario A workflow:

```
content: apply brand-voice v1.2 framing — locked decision #3 across canonical posts

Sync 9 posts/* files from parent repo's canonical sources. Drops bounded "N-post"
framing in prose per locked decision #3 from plans/260503-1232-platform-foundation.
Frontmatter `series_total` unchanged at '33' (schema field, not surfaced count).

Affected files (verbatim per-file change summary):
- posts/AGENTS.md            — header tagline, social-row count drop, schema-lock clarification, series-extension note
- posts/post-01-series-launch/post.md     — added Post 33: Orbit entry to "rest of the series" listing
- posts/post-09-code-tales/post.md        — "33-post arc" → schema-neutral "the rest"
- posts/post-18-sdk-vs-cli/post.md        — subtitle + closing italic both stripped of "32-post" framing
- posts/post-20-crucible/social/*.md      — 3 adapters stripped of "32-post Agentic Development series" tagline
- posts/post-25-docs-for-non-human-readers/post.md             — 2 in-prose samples (blockquote + code-block) updated to "Agentic Development field journal"
- posts/post-25-docs-for-non-human-readers/social/linkedin-article.md — code-block sample updated
- posts/post-28-ai-pattern-detector/post.md                    — TL;DR "33-post corpus" → "full post corpus"

Gates: voice fingerprint PASS (cosine ≥ 0.82), AI-pattern scan PASS, manual
bounded-count grep PASS (zero live matches).

See parent repo for PR description + brand-voice guidelines doc.
```

### R-3 — Write the superproject root commit message

```
docs(brand-voice): generate v1.2 guidelines + apply locked decision #3

New canonical artifacts:
- .claude/brand-voice-guidelines.md (v1.2, 888 lines, all 7 open questions resolved)
- plans/260519-brand-discovery/discovery-report.md (the discovery anchor)
- .gitignore line 78: !.claude/brand-voice-guidelines.md exception so guidelines are tracked

Locked decision #3 framing applied across:
- README.md: "Field notes from agentic development" tagline; "Posts 33" badge → "Field journal"
- CONTRIBUTING.md: drop "N canonical posts" + "frozen at N" bounded-count phrasing
- posts/AGENTS.md: tagline + schema-lock clarification
- 8 posts/* files: bounded-count framing replaced with "Agentic Development field journal"

Submodule pin (site/) bumped to incorporate mirrored content edits.

Per plans/260503-1232-platform-foundation/plan.md §D8 + spec-new-post.md:123:
- `series_total` remains in frontmatter as schema field (current value '33')
- The value never surfaces as bounded count in prose
- Tagline canon: "Field notes from agentic development"
- Register self-description canon: "the Agentic Development field journal"

Companion technical voice doc (docs/brand-voice-reference.md) kept as separate
tracked reference — cross-linked from guidelines §13.

Gates: see .prompts/005-voice-gates-current-edits-do/gate-report.md
- pnpm content:scan PASS for all 5 affected post bodies
- pnpm content:voice PASS for all 5 (per-post cosine ≥ 0.82)
- Manual bounded-count grep: 0 live matches across all 13 changed files

Validation evidence: zero remaining live "N lessons" / "N-post" / "of N" / "frozen
at N" references in brand-facing content. The one historical reference in
docs/content-audit-2026-04/adg-inspection.md:126 is a date-stamped April audit
snapshot, intentionally preserved as historical record.
```

### R-4 — Write the submodule pin-bump commit message

```
chore(site): bump submodule pin for brand-voice v1.2 framing

Submodule HEAD moves from <OLD_SHA> to <NEW_SHA> incorporating the 9-file
content mirror per locked decision #3. Three-way SHA invariant verified:
superproject pointer == site HEAD == ready for Vercel build.
```

(Replace `<OLD_SHA>` and `<NEW_SHA>` with actual SHAs at commit time. Current pin per `git submodule status site` is `2143bd910d98c7d6b2aca24d859521dd7a5017a2`.)

### R-5 — Write the PR description body

Use this template, filling in evidence citations from prompt 005 output:

```markdown
## What

Apply brand-voice v1.2 across the canonical content surface per **locked decision #3**
from `plans/260503-1232-platform-foundation/plan.md §D8`:

> "Replace 'Post N of 32' with 'Post N — Agentic Development field journal' or
> drop position? **REPLACE** with field-journal suffix. Keeps the post number
> for ordering, drops the bounded count."

This PR adds the canonical v1.2 brand-voice guidelines doc (`.claude/brand-voice-guidelines.md`,
now tracked via `.gitignore` exception) and applies the locked-decision-#3 framing
across 13 user-facing prose surfaces. Frontmatter `series_total` is unchanged
at `'33'` — it remains a schema field, never surfaced as a bounded count in prose.

## Why

`docs/brand-voice-reference.md` contained locked decision #3 (logged 2026-05-03,
re-confirmed in plans `260507-1749` and `260508-2229`) that bounded-count framing
should not appear in prose. The README, CONTRIBUTING, posts/AGENTS.md, and 8 post
bodies/adapters had drifted with "32-post" / "33-post" / "32 lessons" framing that
violates that decision. v1.2 of the guidelines doc resolves all 7 open brand-voice
questions and pins the decision in `.claude/brand-voice-guidelines.md` §10 Q1.

## Changes

### New tracked artifacts
- `.claude/brand-voice-guidelines.md` — v1.2 canonical guidelines (888 lines, 13 sections)
- `plans/260519-brand-discovery/discovery-report.md` — discovery anchor
- `.gitignore` line 78: explicit tracking exception for the guidelines doc

### Brand-voice-aligned content edits (13 files)
- `README.md` — 4 edits: tagline ("Field notes from agentic development"), badge ("field-journal"), content-row, area-table
- `CONTRIBUTING.md` — 3 edits: "canonical posts" (drop N), "closed to outside additions" (drop frozen-at-N), frontmatter example comment
- `posts/AGENTS.md` — 4 edits: header tagline, social-row count drop, schema-lock clarification, series-extension note
- `posts/post-01-series-launch/post.md` — added `Post 33: Orbit` entry
- `posts/post-09-code-tales/post.md` — "33-post arc" → "the rest"
- `posts/post-18-sdk-vs-cli/post.md` — subtitle + closing italic both stripped
- `posts/post-20-crucible/social/{linkedin-article,linkedin,newsletter}.md` — 3 strips
- `posts/post-25-docs-for-non-human-readers/post.md` — 2 strips (blockquote + code-block sample)
- `posts/post-25-docs-for-non-human-readers/social/linkedin-article.md` — code-block sample
- `posts/post-28-ai-pattern-detector/post.md` — TL;DR "33-post corpus" → "full post corpus"

### Submodule update
The `site/` submodule HEAD bumps from `2143bd910...` to a new SHA incorporating
the 9-file content mirror. This is required because `site/posts/*` is TRACKED in
the submodule (verified via `git ls-files`), so the canonical-topology rsync edge
requires a manual mirror + submodule commit + pin bump (see `docs/canonical-topology.md §7a`).

## Gates (per CONTRIBUTING.md "PR gates" table)

| Gate | Command | Status | Evidence |
|---|---|---|---|
| Lint | `cd site && pnpm lint` | (run before merge) | — |
| Build | `cd site && pnpm build` | (run before merge) | — |
| ValidationForge | `/validate-ci` on affected journeys | (run before merge) | — |
| Voice pipeline — scan | `pnpm content:scan` | ✅ PASS | `.prompts/005-voice-gates-current-edits-do/scan-output.txt` |
| Voice pipeline — fingerprint | `pnpm content:voice` | ✅ PASS (cosine X.XX–X.XX per-post) | `.prompts/005-voice-gates-current-edits-do/voice-output.txt` |
| Manual bounded-count grep | (see below) | ✅ 0 live matches | `.prompts/005-voice-gates-current-edits-do/manual-gate-output.txt` |
| Code review | Maintainer approval | (request review) | — |

### Bounded-count sweep evidence

```bash
$ grep -rn --include="*.md" -E "32 lessons|33 lessons|32-post|33-post|of 32|of 33|series is frozen at" . \
  | grep -v ".archive/" | grep -v "evidence/" | grep -v "consistency-reports/" \
  | grep -v ".sisyphus/" | grep -v "audit-evidence/" | grep -v "plans/" \
  | grep -v ".remember/" | grep -v "wt/" | grep -v ".prompts/" \
  | grep -v "docs/brand-voice-reference.md" | grep -v ".claude/brand-voice-guidelines.md" \
  | grep -v "docs/content-audit-2026-04/"

# Zero live matches.
```

The one historical reference in `docs/content-audit-2026-04/adg-inspection.md:126`
is a date-stamped April audit snapshot. Intentionally preserved as historical
record, not edited.

## Three-way SHA invariant (post-merge deploy verification)

Per `docs/canonical-topology.md §7a`, run after merge:

```bash
git submodule status site
# Output: <NEW_SHA> site (heads/main)

# Three SHAs must match:
SUPER_PIN=$(git submodule status site | awk '{print $1}' | tr -d ' ')
SITE_HEAD=$(cd site && git rev-parse HEAD)
# VERCEL_SHA = read from Vercel deployment dashboard

test "$SUPER_PIN" = "$SITE_HEAD" && echo "OK: super == site"
# Then verify VERCEL_SHA matches in dashboard
```

Drift on any pair = HARD HALT.

## Open follow-up (separate PR)

A comprehensive v1.2 sweep across the entire repo (site components, all post
variations, all social adapters not in this PR's scope, all READMEs in
companion repo siblings, in-code string literals carrying bounded-count text)
will land as a follow-up PR. See `.prompts/007-v1.2-comprehensive-sweep-plan/` +
`.prompts/008-v1.2-comprehensive-sweep-do/`.

## Validation discipline note

No tests added — per `.claude/CLAUDE.md` (VF playbook) Iron Rule #2. This is a
content + governance change; the voice gates + manual greps ARE the validation.
Functional validation evidence: zero live bounded-count matches across all
brand-facing surfaces.
```

### R-6 — Build the deploy checklist

Append to the PR description (or save as separate `deploy-checklist.md`):

```markdown
## Deploy checklist (post-merge)

- [ ] Confirm Vercel auto-deploy triggered from `main` push
- [ ] Verify `withagents.dev` (apex) returns 200 + serves updated README hero
- [ ] Verify `vf.withagents.dev` returns 200 (subdomain rewrite still working)
- [ ] Spot-check 3 post URLs that had content edits:
      - `withagents.dev/posts/post-01-series-launch`
      - `withagents.dev/posts/post-18-sdk-vs-cli`
      - `withagents.dev/posts/post-28-ai-pattern-detector`
- [ ] Confirm rendered output does NOT contain "32 lessons" / "33 lessons" / "32-post" / "33-post" / "of 33" / "of 32"
- [ ] Confirm Open Graph cards still generate (`site/public/og-*.png`)
- [ ] Run a final `curl -I https://withagents.dev/feed.xml | head -5` — RSS feed reachable
- [ ] Three-way SHA invariant verified per Section above
```

### R-7 — Write the exact git command sequence

For copy-paste execution:

```bash
# === STEP 1: Stage and commit inside the submodule ===
cd /Users/nick/Desktop/blog-series/site
git add posts/AGENTS.md \
        posts/post-01-series-launch/post.md \
        posts/post-09-code-tales/post.md \
        posts/post-18-sdk-vs-cli/post.md \
        posts/post-20-crucible/social/linkedin-article.md \
        posts/post-20-crucible/social/linkedin.md \
        posts/post-20-crucible/social/newsletter.md \
        posts/post-25-docs-for-non-human-readers/post.md \
        posts/post-25-docs-for-non-human-readers/social/linkedin-article.md \
        posts/post-28-ai-pattern-detector/post.md
git commit -F /Users/nick/Desktop/blog-series/.prompts/006-pr-draft-do/submodule-commit-message.txt
SUBMODULE_NEW_SHA=$(git rev-parse HEAD)
git push origin main
cd ..

# === STEP 2: Stage and commit at superproject root ===
git add .gitignore \
        README.md \
        CONTRIBUTING.md \
        posts/AGENTS.md \
        posts/post-01-series-launch/post.md \
        posts/post-09-code-tales/post.md \
        posts/post-18-sdk-vs-cli/post.md \
        posts/post-20-crucible/social/linkedin-article.md \
        posts/post-20-crucible/social/linkedin.md \
        posts/post-20-crucible/social/newsletter.md \
        posts/post-25-docs-for-non-human-readers/post.md \
        posts/post-25-docs-for-non-human-readers/social/linkedin-article.md \
        posts/post-28-ai-pattern-detector/post.md \
        .claude/brand-voice-guidelines.md \
        plans/260519-brand-discovery/discovery-report.md
git commit -F /Users/nick/Desktop/blog-series/.prompts/006-pr-draft-do/root-commit-message.txt

# === STEP 3: Bump the submodule pin in superproject and commit ===
git add site
git commit -F /Users/nick/Desktop/blog-series/.prompts/006-pr-draft-do/pin-bump-commit-message.txt
git push origin <BRANCH>

# === STEP 4: Verify three-way SHA invariant ===
test "$(git submodule status site | awk '{print $1}' | tr -d ' ')" = "$SUBMODULE_NEW_SHA" \
  && echo "✓ super.pin == site.HEAD" \
  || echo "✗ HARD HALT — submodule drift"

# === STEP 5: Open PR ===
# Use gh CLI or web UI; description body from pr-description.md
gh pr create --title "docs(brand-voice): v1.2 guidelines + locked decision #3 framing" \
             --body-file /Users/nick/Desktop/blog-series/.prompts/006-pr-draft-do/pr-description.md \
             --base main \
             --head <BRANCH>
```

## Output specification

Write these to `.prompts/006-pr-draft-do/`:

- `pr-description.md` — the full PR body (R-5 + R-6)
- `root-commit-message.txt` — R-3 commit message
- `submodule-commit-message.txt` — R-2 commit message
- `pin-bump-commit-message.txt` — R-4 commit message
- `deploy-checklist.md` — R-6 standalone (also in PR body)
- `git-command-sequence.sh` — R-7 as an executable script (chmod +x)
- `SUMMARY.md` — see structure below

## SUMMARY.md required structure

```markdown
# PR draft ready — brand-voice v1.2 application

**PR description and 3 commit messages ready for review and execution.**

## Key Findings
- 13 root files + 2 new tracked files + submodule pin bump = 1 PR
- 3 commits structured: submodule first, then root with content edits, then root with pin bump
- Voice gates from prompt 005 cited as PR evidence
- Comprehensive sweep (007 + 008) explicitly flagged as separate follow-up PR

## Files Created
- `.prompts/006-pr-draft-do/pr-description.md`
- `.prompts/006-pr-draft-do/root-commit-message.txt`
- `.prompts/006-pr-draft-do/submodule-commit-message.txt`
- `.prompts/006-pr-draft-do/pin-bump-commit-message.txt`
- `.prompts/006-pr-draft-do/deploy-checklist.md`
- `.prompts/006-pr-draft-do/git-command-sequence.sh`

## Decisions Needed
- Branch name for the PR (suggested: `brand/voice-v1.2-locked-decision-3`)
- Whether to squash or preserve all 3 commits in the merge (recommend preserve)

## Blockers
- (If prompt 005 reported any FAILs) — those need fixing before this PR ships
- Otherwise: None

## Next Step
- User reviews pr-description.md, runs git-command-sequence.sh after confirming
- After merge: deploy-checklist.md drives the Vercel verification pass
- Then: proceed to prompt 007 (comprehensive sweep plan)
```

## Success criteria

1. PR description contains every required CONTRIBUTING.md section: What, Why, Changes, Gates (with evidence), Validation discipline note
2. Three commit messages all use Conventional Commits prefix
3. Submodule commit message is self-contained (references parent repo for context)
4. Three-way SHA invariant verification step is included with exact commands
5. Deploy checklist hits every relevant Vercel domain
6. Git command sequence is paste-able as-is
7. No invented file paths or invented commit SHAs

## Failure-recovery notes for the agent running this prompt

- **If prompt 005 reported any FAIL:** STOP. Do not draft this PR. Surface the FAIL and recommend revising flagged content first.
- **If `git status` shows additional unrelated modifications** (e.g., audit-evidence/ that should be in another PR): exclude them from the git-add commands AND mention the scoping decision in the PR description.
- **If the branch isn't yet created:** include a `git checkout -b <BRANCH>` step at the top of `git-command-sequence.sh`.
- **If submodule isn't on `main`:** check with `cd site && git status` — if HEAD is detached or on a feature branch, include `git checkout main` step before the submodule commit.
