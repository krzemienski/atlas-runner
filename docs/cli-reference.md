# CLI reference

Full reference for the `atlas-runner` bash CLI. Every env var, every flag, every exit code, every log layer.

## Synopsis

```bash
PROMPT_FILE=<path> atlas-runner
echo "your prompt" | PROMPT_FILE=- atlas-runner
PROMPT_FILE=p.md MODEL=claude-opus-4-7 MAX_TURNS=400 atlas-runner
RESUME_ID=<session-id> atlas-runner
```

The v0.1 CLI is env-var-driven. v1.0 adds an argparse layer with named flags that mirror the env vars (per PRD §10).

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `PROMPT_FILE` | (required unless `RESUME_ID` set) | Path to a prompt file, or `-` for stdin |
| `RESUME_ID` | unset | Resume a prior session by its captured session id |
| `MODEL` | `claude-opus-4-7` | Claude model id |
| `MAX_TURNS` | `250` | Cap on agent turns per run |
| `PERMISSION_MODE` | `acceptEdits` | One of `acceptEdits`, `bypassPermissions`, `default`, `plan` |
| `PROJECT_DIR` | `$PWD` | Working directory passed via `--add-dir` |
| `RUN_ID` | `run-YYYYMMDD-HHMMSS[-LABEL]` | Slug for log filenames |
| `RUN_LABEL` | empty | Human label appended to `RUN_ID` |
| `LOG_DIR` | `$PROJECT_DIR/logs` | Where the 8 log layers land |
| `VIZ` | `<install>/scripts/claude_viz.py` | Path to the TUI visualizer |
| `MCP_TIMEOUT` | `600000` (10 min, in ms) | Timeout for long-running MCP tools |
| `ADD_DIRS` | empty | Space-separated extra `--add-dir` paths |
| `NO_TUI` | `0` | Set `1` to skip TUI; logs still capture everything |
| `QUIET_MAC` | `0` | Set `1` to skip macOS notification + voice announcement |

## Examples

### Single prompt with custom log directory

```bash
PROMPT_FILE=prompt.md \
LOG_DIR=/var/log/atlas \
RUN_LABEL=prod-cron \
atlas-runner
```

### Background unattended run (no TUI)

```bash
PROMPT_FILE=prompt.md \
NO_TUI=1 \
QUIET_MAC=1 \
atlas-runner > /dev/null 2>&1 &
```

### Use a different model with high turn cap

```bash
PROMPT_FILE=long-task.md \
MODEL=claude-sonnet-4-6 \
MAX_TURNS=500 \
atlas-runner
```

### Pipe a prompt via stdin

```bash
echo "Summarize the file at $HOME/notes.md in 3 sentences." | \
  PROMPT_FILE=- atlas-runner
```

### Resume an interrupted run

```bash
RESUME_ID=$(cat logs/run-20260519-143412-prompt.session) atlas-runner
```

### Plan mode (no file edits)

```bash
PROMPT_FILE=analyze.md \
PERMISSION_MODE=plan \
atlas-runner
```

### Extra `--add-dir` paths

```bash
PROMPT_FILE=cross-repo.md \
ADD_DIRS="/path/to/repo-a /path/to/repo-b" \
atlas-runner
```

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Successful run, session captured |
| 2 | Preflight failure: missing required binary, missing prompt file, or invalid args |
| 1 | `claude` exited non-zero |
| 130 | User interrupted via Ctrl-C (per POSIX SIGINT convention) |
| 143 | Process killed via SIGTERM |
| Other | Whatever `claude` returned |

Chain runners should branch on exit code:

```bash
PROMPT_FILE=step1.md atlas-runner
case $? in
  0)   echo "step 1 passed" ;;
  2)   echo "preflight failed — fix and retry" ; exit 1 ;;
  130) echo "interrupted; resume with RESUME_ID=$(cat logs/*.session)" ; exit 1 ;;
  *)   echo "step 1 failed; check logs/*.errors.log" ; exit 1 ;;
esac
```

## Log layers

Every successful run produces ten files in `$LOG_DIR` named `<run-id>.<extension>`:

| File | Format | Contents |
|---|---|---|
| `<run-id>.raw.log` | text | Every byte from `claude` stdout, including `--debug` noise |
| `<run-id>.jsonl` | JSON lines | Stream-json events filtered to JSON-only lines |
| `<run-id>.events.jsonl` | JSON lines | Normalized event timeline (written by TUI) |
| `<run-id>.tools.csv` | CSV | One row per `tool_use` event: `timestamp,name,duration_ms,input_preview` |
| `<run-id>.agents.jsonl` | JSON lines | Subagent spawn/result/completion events |
| `<run-id>.tokens.csv` | CSV | Per-message token usage |
| `<run-id>.errors.log` | text | Events with error indicators |
| `<run-id>.debug.log` | text | `claude --debug` stderr |
| `<run-id>.session` | text | Single line: captured Claude session id |
| `<run-id>.summary.json` | JSON | Full run summary at end-of-stream |

### Inspecting logs

```bash
# Just the session id
cat logs/run-*.session

# Just the tool calls, pretty-printed
column -t -s, logs/run-*.tools.csv | less

# Just the subagent activity
jq -c '.' logs/run-*.agents.jsonl | less

# Just the errors
cat logs/run-*.errors.log

# Token totals
awk -F, '{i+=$2; o+=$3} END {print "input="i" output="o}' logs/run-*.tokens.csv

# Find all runs from a date
ls -la logs/run-20260519*.session

# Top tool by call count
awk -F, '{print $2}' logs/run-*.tools.csv | sort | uniq -c | sort -rn | head
```

## TUI controls (runtime)

The TUI is non-interactive in v0.1 — it observes the stream and renders. v1.0 adds:

| Key | Action (v1.0) |
|---|---|
| `q` | Quit (preserves all logs) |
| `p` | Pause/resume rendering (logs continue) |
| `↑/↓` | Scroll Recent tools panel |
| `/` | Filter events panel |

## Interrupting a run

Ctrl-C sends SIGINT. The bash trap prints:

```
interrupted. resume with:
    claude --resume <captured-session-id>
logs at: ./logs/<run-id>.*
```

Logs flush cleanly before exit. Resume by capturing the session id (already saved to `<run-id>.session`).

## Resuming

```bash
RESUME_ID=<session-id> atlas-runner
```

The driver invokes `claude --resume <session-id>` and continues capturing into a new `<run-id>` (the original run-id is preserved in the log filenames; the resumed run gets a fresh one). Both runs share a session id; the second run's `.session` file matches the first.

## Output to non-terminal

If stdout is not a TTY, the TUI auto-disables (equivalent to `NO_TUI=1`). Logs still capture everything. This makes Atlas Runner usable in CI without explicit flag-flipping.

## See also

- [`chain-spec.md`](chain-spec.md) — declarative YAML chains (v0.5 target)
- [`python-api.md`](python-api.md) — Python equivalent of the CLI
- [`tui-spec.md`](tui-spec.md) — what each TUI panel shows
- [`troubleshooting.md`](troubleshooting.md) — common failure modes
- [`../bin/atlas-runner`](../bin/atlas-runner) — the actual script (233 lines, well-commented)
