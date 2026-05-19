#!/usr/bin/env bash
# run-iter-9.sh — HISTORICAL EXAMPLE caller, project-specific.
#
# Original use: drove iteration 9 of the full-ui-experience-audit project with
# live TUI visualization. Predates Atlas Runner's `atlas-runner` CLI but uses
# the same `claude -p | claude_viz.py` pattern that Atlas Runner generalizes.
#
# Use as a template for your own per-project chain runners — replace PROJECT_DIR
# and PROMPT_FILE, and update VIZ to point at Atlas Runner's installed visualizer.
# For new work, prefer the `atlas-runner` CLI directly or compose via the
# brand-voice-v1.2-chain.sh-style wrapper in this same examples/ directory.
#
# Usage: ./run-iter-9.sh
#
# Requires: claude (CLI), python3 with `rich` installed, claude_viz.py.

set -euo pipefail

# ----- config -----
PROJECT_DIR="${PROJECT_DIR:-$HOME/Desktop/full-ui-experience-audit-iter-9}"
PROMPT_FILE="${PROMPT_FILE:-.prompts/001-iter-9-drive-do/001-iter-9-drive-do.md}"
MODEL="${MODEL:-claude-opus-4-7}"
MAX_TURNS="${MAX_TURNS:-250}"
PERMISSION_MODE="${PERMISSION_MODE:-acceptEdits}"
RUN_ID="iter-9-$(date +%Y%m%d-%H%M%S)"
LOG_DIR="${LOG_DIR:-logs}"
VIZ="${VIZ:-$(dirname "$0")/../../scripts/claude_viz.py}"   # Atlas Runner's visualizer

# ----- prep -----
cd "$PROJECT_DIR"
mkdir -p "$LOG_DIR"

RAW="$LOG_DIR/$RUN_ID.raw.log"
JSONL="$LOG_DIR/$RUN_ID.jsonl"
TOOLS="$LOG_DIR/$RUN_ID.tools.log"
SESSION="$LOG_DIR/$RUN_ID.session"

# Don't let long MCP tools (Playwright, simctl, repomix on big repos) timeout
export MCP_TIMEOUT="${MCP_TIMEOUT:-600000}"

# Resume hint on Ctrl-C
trap 'echo; echo "interrupted. resume with:"; echo "    claude --resume $(cat \"$SESSION\" 2>/dev/null || echo \"<session_id>\")"' INT TERM

# ----- run -----
# We split the stream three ways:
#   1. raw → tee to .raw.log (everything, including --debug noise)
#   2. JSON-only filter → tee to .jsonl (clean audit trail)
#   3. JSON-only filter → claude_viz.py (live TUI)
# A side-fanout extracts the session_id and tool-call feed.
claude \
  --model "$MODEL" \
  --permission-mode "$PERMISSION_MODE" \
  --max-turns "$MAX_TURNS" \
  --add-dir "$PROJECT_DIR" \
  --output-format stream-json --include-partial-messages \
  --verbose --debug \
  -p "$(cat "$PROMPT_FILE")" \
  2>&1 \
  | tee "$RAW" \
  | grep --line-buffered -E '^\{' \
  | tee "$JSONL" \
  | tee >(jq -r --unbuffered '
        select(.type=="system" and .subtype=="init") | .session_id
      ' > "$SESSION" 2>/dev/null) \
  | tee >(jq -r --unbuffered '
        select(.message.content[]?.type=="tool_use")
        | .message.content[] | select(.type=="tool_use")
        | "[\(now|todate)] \(.name) \((.input | tostring)[0:160])"
      ' > "$TOOLS" 2>/dev/null) \
  | python3 "$VIZ" --max-turns "$MAX_TURNS"

EXIT=${PIPESTATUS[0]}

# ----- post-run -----
echo
echo "=== run artifacts ==="
echo "  raw:     $RAW"
echo "  jsonl:   $JSONL"
echo "  tools:   $TOOLS"
echo "  session: $(cat "$SESSION" 2>/dev/null || echo '(not captured)')"
echo "  exit:    $EXIT"

# Mac niceties
if [[ "$OSTYPE" == "darwin"* ]]; then
  osascript -e "display notification \"Exit $EXIT — $RUN_ID\" with title \"Claude Code\"" 2>/dev/null || true
  if [[ "$EXIT" == "0" ]]; then
    say "Iteration nine complete" 2>/dev/null || true
  else
    say "Iteration nine exited with code $EXIT" 2>/dev/null || true
  fi
fi

exit "$EXIT"
