# Prompt 005 — Run pipeline voice gates on current brand-voice v1.2 edits

<purpose>Do</purpose>
<topic>voice-gates-current-edits</topic>
<chain_position>1 of 4 in the brand-voice-v1.2 application chain</chain_position>
<expected_runtime>5–15 minutes</expected_runtime>

---

## Objective

Run the three pipeline voice gates against the **13 root + 9 submodule files** modified during the 2026-05-19 brand-voice resolution session. Block downstream work (PR draft, comprehensive sweep) until all three gates PASS for every changed file. This prompt does NOT modify content — it validates that the locked-decision-#3 framing applied so far is compatible with the voice fingerprint and AI-pattern detector.

## Why this matters

Per `CONTRIBUTING.md`, a PR cannot merge to `main` without `pnpm content:scan`, `pnpm content:humanize`, and `pnpm content:voice` all passing. The brand-voice v1.2 application changed user-facing prose across 13 files; we need to confirm none of those edits accidentally introduced AI-tells, em-dash overuse, or voice drift before the PR is opened. **Gates run on the canonical root sources** (`posts/post-NN/post.md`), NOT the submodule mirrors — those are byte-identical copies and would only get tested redundantly.

## Context (anchor files)

- @.claude/brand-voice-guidelines.md — v1.2 canonical guidelines, all 7 Q resolved (§2 voice attributes, §10 Q1 locked-decision-#3 resolution)
- @docs/brand-voice-reference.md — tracked technical companion: citation grammar, AI-tell kill list, sentence rhythm samples, voice-diff procedure
- @CONTRIBUTING.md — pipeline command reference (§"Running the pipeline on your change")
- @posts/AGENTS.md — frontmatter lock + voice-fingerprint requirements
- @scripts/content-pipeline/config/thresholds.json — fingerprint thresholds (cosine ≥ 0.82 whole-doc, no para >0.30 below mean)

## Files in scope (canonical sources only)

**Root posts/ (canonical edits this session):**

1. `posts/AGENTS.md` — 4 prose edits
2. `posts/post-01-series-launch/post.md` — Post 33 line added
3. `posts/post-09-code-tales/post.md` — "33-post arc" → "the rest" strip
4. `posts/post-18-sdk-vs-cli/post.md` — subtitle + closing italic both stripped
5. `posts/post-20-crucible/social/linkedin-article.md` — 1 strip
6. `posts/post-20-crucible/social/linkedin.md` — 1 strip
7. `posts/post-20-crucible/social/newsletter.md` — 1 strip
8. `posts/post-25-docs-for-non-human-readers/post.md` — 2 strips (blockquote + code-block sample)
9. `posts/post-25-docs-for-non-human-readers/social/linkedin-article.md` — code-block sample
10. `posts/post-28-ai-pattern-detector/post.md` — TL;DR strip

**Repo-root governance files (gate manually — these don't go through the post pipeline):**

- `README.md`
- `CONTRIBUTING.md`
- `.gitignore`

The repo-root files don't run through `pnpm content:*` (which is post-corpus-specific). Instead, manually verify they (a) use only sanctioned terminology from §3 of the guidelines, (b) carry no AI-tells per §2.2 + `docs/brand-voice-reference.md` "AI-tell kill list", (c) match the tone profile from §2.6 for their surface (README and CONTRIBUTING both fall under "README" surface).

## Requirements

### R-1 — Generate a run-id

The `pnpm content:*` commands all take a `<run-id>` argument. Generate a run-id of the form `gate-260519-NNNN` where `NNNN` is a 4-digit sequential number (or a timestamp-based suffix). Use the same run-id across all three gate commands.

If `pnpm content:*` requires a prior `pnpm content:mine <slug>` step to materialize the run, run it once per affected post slug to seed the run-id directory. If `content:mine` is not strictly required (some pipeline versions allow ad-hoc run-ids), proceed directly to `content:scan`.

### R-2 — Run AI-pattern scan on each post

For each post in the file list above (NOT social adapters, NOT repo-root governance files — only `posts/post-NN/post.md`):

```bash
cd site && pnpm content:scan <run-id> --post posts/<slug>/post.md
```

Or if the pipeline is post-set rather than per-post, run one batch invocation:

```bash
cd site && pnpm content:scan <run-id> --posts post-01-series-launch,post-09-code-tales,post-18-sdk-vs-cli,post-25-docs-for-non-human-readers,post-28-ai-pattern-detector
```

(Note: post-20-crucible/post.md was NOT directly edited — only its social adapters. Per `posts/AGENTS.md`, social adapters may not be in `content:scan` scope; if not, gate them manually against §2.2 + §3.7 forbidden-phrase lists by grep.)

Capture stdout/stderr to `.prompts/005-voice-gates-current-edits-do/scan-output.txt`. If any post is flagged for AI-tells or pattern violations, log the exact violation lines and proceed to R-3.

### R-3 — Apply targeted humanize pass (if needed)

For any post that R-2 flagged:

```bash
cd site && pnpm content:humanize <run-id>
```

`humanize` rewrites ONLY the flagged passages, not the whole post. After it runs, compare the rewritten passages against the original (the brand-voice v1.2 edits) to confirm: (a) the locked-decision-#3 framing was preserved (no "32-post" or "33 lessons" framing re-introduced), (b) the technical-claim content was preserved, (c) the voice didn't drift toward humanize-default templates.

If humanize introduces drift, log it in `humanize-conflicts.txt` and **do NOT auto-apply** — flag for user review.

### R-4 — Run voice fingerprint check

```bash
cd site && pnpm content:voice <run-id>
```

Per `CONTRIBUTING.md §3` and guidelines §2.3:
- **Whole-document threshold:** cosine similarity ≥ 0.82 vs post-01..18 corpus mean
- **Per-paragraph floor:** no paragraph more than 0.30 below the document's paragraph mean

Capture the per-post similarity scores. If any post is below threshold, log the specific failing paragraphs and surface for user review. Do NOT auto-correct — voice fingerprint failures need human judgment.

### R-5 — Manual gate on repo-root + social adapters

The pipeline doesn't cover `README.md`, `CONTRIBUTING.md`, `.gitignore`, or `posts/*/social/*.md`. For each of these:

1. **Grep for AI-tells** from `docs/brand-voice-reference.md` kill list:
   ```bash
   grep -nE "delve into|crucial|vital|landscape|navigate|realm|leverage|utilize|truly groundbreaking|comprehensive guide|deep dive|robust solution|cutting-edge|state-of-the-art|best-in-class|game-changer|revolutionary|unleash|let's dive into|in essence|in short" README.md CONTRIBUTING.md posts/post-20-crucible/social/*.md posts/post-25-docs-for-non-human-readers/social/linkedin-article.md
   ```

2. **Grep for bounded-count drift** (the locked-decision-#3 line):
   ```bash
   grep -nE "32 lessons|33 lessons|32-post|33-post|of 32|of 33|32 canonical posts|series is frozen at" README.md CONTRIBUTING.md posts/post-20-crucible/social/*.md posts/post-25-docs-for-non-human-readers/social/linkedin-article.md
   ```

3. **Em-dash count per paragraph** (max 2 per paragraph per §2.1 #9):
   ```bash
   awk 'BEGIN{RS=""} {n=gsub(/—/,"&"); if (n>2) print FILENAME":"NR" em-dashes="n":\n"$0"\n"}' README.md CONTRIBUTING.md
   ```

4. **Forbidden phrases from guidelines §3.7** (extended list — revolutionizing, transforming, unprecedented, synergy, journey, DNA, passion, thrilled, excited, etc.).

Log results to `manual-gate-output.txt`. Zero matches across all three checks = PASS.

### R-6 — Produce gate report

Write `gate-report.md` summarizing per-file:

```markdown
| File | content:scan | content:humanize | content:voice | manual grep | Overall |
|------|--------------|------------------|---------------|-------------|---------|
| posts/post-01-series-launch/post.md | PASS | (n/a) | 0.91 PASS | n/a | ✅ PASS |
| posts/post-09-code-tales/post.md | … | … | … | … | … |
| README.md | (n/a) | (n/a) | (n/a) | 0 hits | ✅ PASS |
| ... | ... | ... | ... | ... | ... |
```

For any FAIL, include:
- Specific failing line / passage
- Expected vs. observed
- Recommended fix OR escalation note

## Output specification

Write all outputs to `.prompts/005-voice-gates-current-edits-do/`:

- `scan-output.txt` — raw `content:scan` output
- `humanize-output.txt` — `content:humanize` output (only if R-3 fired)
- `voice-output.txt` — raw `content:voice` output with per-post scores
- `manual-gate-output.txt` — repo-root + social grep output
- `gate-report.md` — the summary table above
- `SUMMARY.md` — see structure below

## SUMMARY.md required structure

```markdown
# Voice gates report — brand-voice v1.2 current edits

**[ALL PASS | N FAIL]**

## Key Findings
- All 5 posts that ran through the pipeline scored ≥ 0.X cosine similarity (threshold 0.82)
- Manual gate on 4 repo-root + social files: 0 bounded-count hits, 0 AI-tell hits, 0 em-dash overflows
- (List any specific notable results)

## Files Created
- `.prompts/005-voice-gates-current-edits-do/scan-output.txt` (N KB)
- `.prompts/005-voice-gates-current-edits-do/voice-output.txt` (N KB)
- `.prompts/005-voice-gates-current-edits-do/gate-report.md` (N lines)

## Decisions Needed
- (List any flagged passages that need user judgment, OR "None" if clean)

## Blockers
- (External: pipeline missing dependency? `pnpm install` not run?) OR "None"

## Next Step
- Proceed to prompt 006 (PR draft) — depends on this gate passing
- OR revise flagged content + re-run before 006
```

## Success criteria

1. All three pipeline commands ran without crashing (exit code 0 or documented expected non-zero)
2. Every file in scope has a row in `gate-report.md` with explicit PASS/FAIL
3. Per-file specific scores or grep counts are captured (not "looks good")
4. `SUMMARY.md` flags any FAIL with actionable next step
5. If everything passes: SUMMARY.md one-liner is "All N files PASS voice gates — ready to draft PR"
6. If anything fails: SUMMARY.md one-liner is "X of N files FAIL — see gate-report.md for fixes before PR"

## Failure-recovery notes for the agent running this prompt

- **If `pnpm content:*` doesn't exist:** check `site/package.json` scripts. If the scripts aren't there, the pipeline may live in `scripts/content-pipeline/`. Fall back to running the underlying Node scripts directly: `node scripts/content-pipeline/scan.mjs <run-id>` (or similar).
- **If `pnpm content:mine` is required first:** mine each affected slug, then proceed.
- **If voice fingerprint threshold is wrong:** check `scripts/content-pipeline/config/thresholds.json` for the current config. Do NOT lower the threshold to make a failing test pass — log the failure and escalate.
- **If `posts/post-20-crucible/post.md` isn't in scope but its social/ files are:** the post.md body wasn't edited this session; only social adapters. Either gate just the body for regression OR skip and only manually gate the social adapters per R-5.
- **NEVER auto-apply humanize rewrites that drift from locked-decision-#3 framing.** Always flag for user review.

## Dependencies satisfied for downstream prompts

This prompt's `gate-report.md` and `SUMMARY.md` will be referenced as `@.prompts/005-voice-gates-current-edits-do/gate-report.md` by prompt 006 (PR draft) — the PR's "Gates" checklist will cite specific per-file results from this report.
