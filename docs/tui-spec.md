# TUI specification

The live dashboard rendered by `scripts/claude_viz.py` during a run. Reference for what each panel shows, how it responds to stream events, and what to expect on small terminals.

## Visual stance

The TUI follows the WithAgents "Operator Console" design register: dense, information-rich, built for an operator monitoring real work. Cockpit, not poster.

Concretely:

- Eight panels visible simultaneously on a 100×40 terminal
- No animations beyond what `rich` provides for streaming state
- No ASCII art beyond panel borders
- Status uses traffic-light semantics: green for PASS-shaped events, red for errors, amber for cautions, cyan for info
- Density over breathing room

## Panel layout (100×40 minimum)

```
   ┌─ Header ─────────────────────────────────────────────────────┐
   │  run-id · model · session-id · elapsed                       │
   ├─ Progress ─────────────────┬─ Tool counts ───────────────────┤
   │  Turn N/MAX_TURNS          │  Read·Write·Bash·Grep·…         │
   │  [████████████░░░░░░] 67%  │  table sorted by call count     │
   ├─ Recent tools ─────────────┴─ Subagents ────────────────────┤
   │  most recent N tool_use    │  spawn/result/completion feed   │
   │  events; durations         │                                 │
   ├─ Tokens ───────────────────┬─ Errors ────────────────────────┤
   │  input · output · cache    │  most recent error_log entries  │
   ├──────────────────────────────────────────────────────────────┤
   │  Last text                                                   │
   │  most recent assistant message body                          │
   └──────────────────────────────────────────────────────────────┘
```

## Panel reference

### Header

| Field | Source | Updates |
|---|---|---|
| `run-id` | `$RUN_ID` env var | once at start |
| `model` | `$MODEL` env var | once at start |
| `session-id` | captured from `system.init` event | once when init arrives |
| `elapsed` | wall-clock since start | every refresh |

Pinned to top, single line. If the terminal is narrower than the header content, fields are abbreviated (run-id truncated mid-string with an ellipsis).

### Progress

| Element | Behavior |
|---|---|
| `Turn N/MAX_TURNS` | Increments on every `message` event with `role: assistant` |
| Progress bar | Width-proportional, fills with `█`, drains with `░` |
| Percentage | `N / MAX_TURNS * 100`, integer |

Saturates at 100% if `N` exceeds `MAX_TURNS` (rare; would indicate a stream-json bug or a non-standard event).

### Tool counts

A table aggregating `tool_use` events. Sorted descending by call count. Top six tools fit; further tools accessible via the Recent tools feed.

| Tool | Count | Last invocation |
|---|---|---|
| `Read` | 23 | 0:00:12 ago |
| `Bash` | 17 | 0:00:03 ago |
| `Grep` | 11 | 0:00:18 ago |
| `Write` | 4 | 0:00:01 ago |
| ... | | |

### Recent tools

Streaming feed of the most recent N `tool_use` events. Each row:

```
  HH:MM:SS  ToolName  input-preview...  Δms
```

The `input-preview` is the JSON `input` field truncated to 60 chars. `Δms` is the duration from `tool_use` to matching `tool_result`. Tools without a result yet show `…` for duration.

### Subagents

Streaming feed of subagent lifecycle events: spawn, result, completion. One row per event:

```
  HH:MM:SS  SPAWN     <agent-name>  parent=<parent-id>
  HH:MM:SS  RESULT    <agent-name>  exit=0  duration=...
  HH:MM:SS  COMPLETE  <agent-name>
```

Useful for runs that spawn many sub-tasks (e.g., the WithAgents brand-voice chain).

### Tokens

Live tally:

```
  Input:        1,234,567
  Output:         234,567
  Cache read:     890,123
  Cache write:     12,345
```

Updates on every `message` event that includes a `usage` block. The Anthropic API reports usage per-message, so this panel grows monotonically during a run.

### Errors

Most recent N error-shaped events. Each row:

```
  HH:MM:SS  <severity>  <one-line message>
```

Severity is inferred from event content: `error`, `warn`, `info`. Errors persist to `<run-id>.errors.log` for full inspection.

### Last text

Bottom panel. Shows the most recent assistant message body in scrolling form. Word-wraps to panel width. When a new message arrives, it replaces the previous one.

This is the panel where you watch what the agent is actually saying.

## Behavior on stream events

| Event type | Panels updated |
|---|---|
| `system.init` | Header (session-id) |
| `message` (assistant) | Progress (turn count), Last text, Tokens (if usage present) |
| `message` (user) | Tokens (if usage present) |
| `tool_use` | Tool counts, Recent tools |
| `tool_result` | Recent tools (Δms calculated) |
| subagent spawn | Subagents |
| subagent result | Subagents |
| subagent complete | Subagents |
| error-shaped event | Errors |
| end-of-stream | Summary panel briefly displayed; then Live exits cleanly |

## Refresh rate

The `rich.Live` instance refreshes at the rate `rich` chooses by default (currently 12.5 Hz). On burst loads (e.g., a tool-heavy phase emitting 50 events/sec), `rich` batches updates so the terminal doesn't tear.

## Small terminal behavior

Below 100×40, panels collapse in this order:

1. < 100 cols wide: Tool counts moves below Recent tools (panels stack vertically)
2. < 80 cols wide: Subagents and Errors collapse to a single rotating panel
3. < 60 cols wide: Tokens collapses to a one-line summary
4. < 40 rows tall: Last text shows only 3 lines
5. < 30 rows tall: TUI gracefully falls back to `NO_TUI=1` mode (warning printed, plain logs still capture)

The 100×40 minimum is the documented support threshold. Below that, behavior is best-effort.

## NO_TUI mode

When `NO_TUI=1` is set OR stdout is not a TTY:

- No `rich.Live` instance
- All 6 derived log layers still write (events, tools, agents, tokens, errors, summary)
- `claude_viz.py` runs in headless-aggregation mode
- A single end-of-run line prints to stdout: `run-id · exit · duration · session-id`

CI use case:

```bash
PROMPT_FILE=prompt.md NO_TUI=1 atlas-runner > /dev/null 2>&1
# All evidence lives in $LOG_DIR
```

## Custom themes

Not in v1.0. The panel layout and colors are fixed. A `--theme` flag is in the v1.x candidate list — see the follow-up registry in `../DECISIONS-LOCKED.md`.

## Performance

Acceptance criteria from PRD §17:

- **AC-04**: TUI renders all six required panels (excluding optional ones) in a 100×40 terminal
- **AC-05**: TUI maintains > 10 fps under sustained 50-events-per-second input `[ACCEPTANCE TARGET — measure in v1.0]`

`rich` is well-tested in the > 10 fps range. If a real workload pushes harder, batching kicks in automatically.

## Implementation reference

The TUI source is at [`../scripts/claude_viz.py`](../scripts/claude_viz.py) (Python, ~774 lines). The Python module wrapper at [`../src/atlas_runner/tui/viz.py`](../src/atlas_runner/tui/viz.py) is a v0.1 subprocess shim; v1.0 replaces it with a native `rich.Live` implementation that loads as part of `atlas_runner.tui`.

## Cross-references

- [`../scripts/claude_viz.py`](../scripts/claude_viz.py) — the visualizer source
- [`../bin/atlas-runner`](../bin/atlas-runner) — invokes the visualizer via subprocess in v0.1
- [`ARCHITECTURE.md`](ARCHITECTURE.md) §"The TUI fan-out" — what gets written to disk vs to the terminal
- [`cli-reference.md`](cli-reference.md) — `NO_TUI` and `VIZ` env vars
- [`../PRD.md`](../PRD.md) §12 — design rationale
