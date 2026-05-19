#!/usr/bin/env bash
# brand-voice-v1.2-chain.sh — EXAMPLE Atlas Runner chain runner for the
# brand-voice v1.2 four-prompt chain (.prompts/005 → 006 → 007 → 008).
#
# This is a real-world example of composing Atlas Runner invocations into a
# multi-phase chain with manual gates between phases. Treat it as a template
# for project-specific chain runners — copy, rename, adjust paths + step names.
#
# Resolves atlas-runner relative to its install location (../../bin/atlas-runner
# from examples/chain-runner/), then invokes it once per step.
#
# The chain has a hard manual gate between Phase A (PR1 prep) and Phase B (PR2 sweep)
# because PR1 must be merged before Phase B runs. The script splits into two phases:
#
#   Phase A:  005-voice-gates-current-edits-do  →  006-pr-draft-do
#             (produces gate-report.md + pr-description.md + git-command-sequence.sh)
#             [user opens and merges PR1 manually]
#   Phase B:  007-v1.2-comprehensive-sweep-plan  →  008-v1.2-comprehensive-sweep-do
#             (produces inventory.csv + plan + executes the sweep + pr2-description.md)
#             [user opens PR2 manually]
#
# Usage (from the project this chain belongs to, e.g. the source repo):
#   bash <atlas-install>/examples/chain-runner/brand-voice-v1.2-chain.sh --phase a
#   bash <atlas-install>/examples/chain-runner/brand-voice-v1.2-chain.sh --phase b
#   bash <atlas-install>/examples/chain-runner/brand-voice-v1.2-chain.sh --phase all
#
# Override RUN_CLAUDE if atlas-runner isn't at the default ../../bin/ path.
#
# Env overrides (all optional):
#   PROJECT_DIR        (default: $PWD — the project the chain runs against)
#   MODEL              (default: claude-opus-4-7)
#   MAX_TURNS          (default: 120 for prompts 005/006, 250 for 007/008)
#   PERMISSION_MODE    (default: acceptEdits)
#   NO_TUI             (set to 1 to skip live TUI; logs still capture everything)
#   AUTO_PROCEED       (set to 1 to skip the inter-prompt confirmation prompts)
#   QUIET_MAC          (set to 1 to skip the say/notification mac niceties)
#
# Resume:
#   If a prompt fails partway, the atlas-runner trap prints a resume command.
#   This wrapper does NOT auto-resume — you'll re-run the failed step manually
#   then re-invoke this wrapper with --phase a or --phase b to continue.
#
# Requirements:
#   claude (CLI), python3 with rich, jq, atlas-runner + claude_viz.py

set -euo pipefail

# --- config ---
PROJECT_DIR="${PROJECT_DIR:-$PWD}"
MODEL="${MODEL:-claude-opus-4-7}"
PERMISSION_MODE="${PERMISSION_MODE:-acceptEdits}"
NO_TUI="${NO_TUI:-0}"
AUTO_PROCEED="${AUTO_PROCEED:-0}"
QUIET_MAC="${QUIET_MAC:-0}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Default: examples/chain-runner/ → ../../bin/atlas-runner. Override RUN_CLAUDE for custom layouts.
RUN_CLAUDE="${RUN_CLAUDE:-$SCRIPT_DIR/../../bin/atlas-runner}"

# --- argparse ---
PHASE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --phase) PHASE="$2"; shift 2 ;;
    --phase=*) PHASE="${1#--phase=}"; shift ;;
    -h|--help)
      sed -n '/^# /,$p' "$0" | sed 's/^# //;/^[^#]/q' | head -40
      exit 0
      ;;
    *)
      echo "ERROR: unknown arg: $1" >&2
      exit 2
      ;;
  esac
done

if [[ -z "$PHASE" ]]; then
  echo "ERROR: --phase {a|b|all} is required" >&2
  echo "  --phase a    Run 005 → 006 (produces PR1 artifacts)" >&2
  echo "  --phase b    Run 007 → 008 (produces PR2 artifacts) — requires PR1 merged first" >&2
  echo "  --phase all  Run a, then prompt user about PR1 merge, then b" >&2
  exit 2
fi

if [[ "$PHASE" != "a" && "$PHASE" != "b" && "$PHASE" != "all" ]]; then
  echo "ERROR: --phase must be 'a', 'b', or 'all'" >&2
  exit 2
fi

# --- preflight ---
test -f "$RUN_CLAUDE" || { echo "ERROR: missing $RUN_CLAUDE" >&2; exit 2; }
test -d "$PROJECT_DIR" || { echo "ERROR: PROJECT_DIR not found: $PROJECT_DIR" >&2; exit 2; }
test -f "$PROJECT_DIR/.claude/brand-voice-guidelines.md" \
  || { echo "ERROR: brand-voice-guidelines.md not at PROJECT_DIR — wrong directory?" >&2; exit 2; }

cd "$PROJECT_DIR"

# --- chain timestamp (shared across all 4 prompts for grouping) ---
CHAIN_TS="$(date +%Y%m%d-%H%M%S)"

# --- prompt-runner function ---
# run_prompt <prompt-name> <max-turns>
# Reads .prompts/<prompt-name>/<prompt-name>.md
# Writes to logs/<prompt-name>-$CHAIN_TS.* via atlas-runner
# Verifies SUMMARY.md exists after, and contains no "FAIL" string
run_prompt() {
  local name="$1"
  local turns="$2"
  local prompt_file=".prompts/${name}/${name}.md"
  local summary_file=".prompts/${name}/SUMMARY.md"
  local label="bv-${name}-${CHAIN_TS}"

  echo
  echo "════════════════════════════════════════════════════════════════"
  echo "  ▶ Step: $name"
  echo "  ▶ Prompt:    $prompt_file"
  echo "  ▶ Run label: $label"
  echo "  ▶ Max turns: $turns"
  echo "════════════════════════════════════════════════════════════════"
  echo

  test -f "$prompt_file" || { echo "ERROR: prompt file missing: $prompt_file" >&2; return 2; }

  # Invoke atlas-runner with the right env
  PROJECT_DIR="$PROJECT_DIR" \
  PROMPT_FILE="$prompt_file" \
  MODEL="$MODEL" \
  MAX_TURNS="$turns" \
  PERMISSION_MODE="$PERMISSION_MODE" \
  RUN_LABEL="$label" \
  NO_TUI="$NO_TUI" \
  QUIET_MAC="$QUIET_MAC" \
  bash "$RUN_CLAUDE"

  local exit_code=$?
  if [[ $exit_code -ne 0 ]]; then
    echo
    echo "  ✗ atlas-runner exited $exit_code on prompt $name"
    echo "  ✗ Chain halted. Check logs/ for raw output."
    return $exit_code
  fi

  # Auto-gate: SUMMARY.md must exist
  if [[ ! -f "$summary_file" ]]; then
    echo
    echo "  ✗ SUMMARY.md not created at $summary_file"
    echo "  ✗ Prompt may have exited cleanly but did not finish its work."
    echo "  ✗ Chain halted."
    return 3
  fi

  # Auto-gate: SUMMARY.md must not contain explicit "FAIL" markers
  # (per prompt 005's "X of N files FAIL" pattern)
  if grep -qE "^\*\*[0-9]+ of [0-9]+ files? FAIL|^\*\*[A-Z]+ FAIL\*\*|FAIL — see" "$summary_file"; then
    echo
    echo "  ✗ SUMMARY.md indicates FAIL state:"
    grep -nE "FAIL" "$summary_file" | head -5
    echo "  ✗ Chain halted. Review the SUMMARY before proceeding."
    return 4
  fi

  # Archive prompt to completed/ on success (per meta-prompts skill convention)
  local completed_dir=".prompts/${name}/completed"
  mkdir -p "$completed_dir"
  if [[ -f "$prompt_file" && ! -f "$completed_dir/$(basename "$prompt_file")" ]]; then
    cp "$prompt_file" "$completed_dir/$(basename "$prompt_file")"
    echo
    echo "  ✓ Prompt archived to $completed_dir/$(basename "$prompt_file")"
  fi

  echo
  echo "  ✓ Step $name: PASS"
  echo
  echo "  ▼ SUMMARY.md preview:"
  echo "  ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄"
  sed -n '1,20p' "$summary_file" | sed 's/^/  /'
  echo "  ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄"
  return 0
}

# --- inter-step continuation prompt ---
ask_proceed() {
  local next="$1"
  if [[ "$AUTO_PROCEED" == "1" ]]; then
    echo "  → AUTO_PROCEED=1: continuing to $next"
    return 0
  fi
  echo
  read -r -p "  Proceed to $next? [Y/n] " ans
  case "${ans:-Y}" in
    Y|y|Yes|yes|"") return 0 ;;
    *) echo "  ⏸ Stopped by user"; return 1 ;;
  esac
}

# --- Phase A: 005 → 006 ---
phase_a() {
  echo
  echo "╔══════════════════════════════════════════════════════════════╗"
  echo "║  PHASE A — PR1 PREP (current-edits gates + PR draft)        ║"
  echo "║  Chain timestamp: $CHAIN_TS                          ║"
  echo "╚══════════════════════════════════════════════════════════════╝"

  # 005: voice gates on current edits (MAX_TURNS 120 — pipeline runs are bounded)
  run_prompt "005-voice-gates-current-edits-do" "${MAX_TURNS_005:-120}"
  ask_proceed "006-pr-draft-do" || return 0

  # 006: PR draft (MAX_TURNS 80 — pure drafting, no pipeline)
  run_prompt "006-pr-draft-do" "${MAX_TURNS_006:-80}"

  echo
  echo "╔══════════════════════════════════════════════════════════════╗"
  echo "║  PHASE A COMPLETE                                            ║"
  echo "║                                                              ║"
  echo "║  Next manual step:                                           ║"
  echo "║    1. cd $PROJECT_DIR"
  echo "║    2. Review .prompts/006-pr-draft-do/pr-description.md       ║"
  echo "║    3. Run .prompts/006-pr-draft-do/git-command-sequence.sh    ║"
  echo "║    4. Open the PR (gh CLI in the script) and merge            ║"
  echo "║                                                              ║"
  echo "║  Then run Phase B:                                            ║"
  echo "║    bash $0 --phase b"
  echo "╚══════════════════════════════════════════════════════════════╝"
}

# --- Phase B: 007 → 008 ---
phase_b() {
  echo
  echo "╔══════════════════════════════════════════════════════════════╗"
  echo "║  PHASE B — PR2 COMPREHENSIVE SWEEP                          ║"
  echo "║  Chain timestamp: $CHAIN_TS                          ║"
  echo "╚══════════════════════════════════════════════════════════════╝"

  # Soft check: confirm PR1 likely merged (canonical files should match current branch)
  # This is informational only; we don't enforce since branch state varies.
  echo
  echo "  ⓘ Preflight: confirming PR1 from Phase A appears merged..."
  if git diff --quiet HEAD -- .claude/brand-voice-guidelines.md 2>/dev/null; then
    echo "  ✓ guidelines doc clean on current branch (PR1 likely merged)"
  else
    echo "  ⚠ guidelines doc has uncommitted changes — PR1 may not be merged yet"
    if [[ "$AUTO_PROCEED" != "1" ]]; then
      ask_proceed "anyway (continue without confirmation)" || return 0
    fi
  fi

  # 007: comprehensive sweep PLAN (MAX_TURNS 250 — inventory is heavy)
  run_prompt "007-v1.2-comprehensive-sweep-plan" "${MAX_TURNS_007:-250}"
  ask_proceed "008-v1.2-comprehensive-sweep-do" || return 0

  # 008: comprehensive sweep DO (MAX_TURNS 500 — multi-wave, many edits, voice gates)
  run_prompt "008-v1.2-comprehensive-sweep-do" "${MAX_TURNS_008:-500}"

  echo
  echo "╔══════════════════════════════════════════════════════════════╗"
  echo "║  PHASE B COMPLETE                                            ║"
  echo "║                                                              ║"
  echo "║  Next manual step:                                           ║"
  echo "║    1. Review .prompts/008-...-do/pr2-description.md           ║"
  echo "║    2. Review .prompts/008-...-do/execution-deviations.md      ║"
  echo "║    3. Open PR2 via gh CLI per pr2-description.md              ║"
  echo "║    4. Open per-repo follow-up PRs from companion-repo-followup║"
  echo "╚══════════════════════════════════════════════════════════════╝"
}

# --- dispatch ---
case "$PHASE" in
  a) phase_a ;;
  b) phase_b ;;
  all)
    phase_a || { echo "Phase A halted — not running Phase B"; exit 1; }
    echo
    echo "  ⏸ Phase A done. PR1 must merge before Phase B."
    if [[ "$AUTO_PROCEED" != "1" ]]; then
      read -r -p "  Has PR1 been merged? Continue to Phase B? [y/N] " ans
      case "${ans:-N}" in
        Y|y|Yes|yes) ;;
        *) echo "  ⏸ Stopping after Phase A. Re-run with --phase b when ready."; exit 0 ;;
      esac
    fi
    phase_b
    ;;
esac
