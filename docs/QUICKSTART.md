# Quick start

Five minutes from install to first run.

## 0. Install

Done? Good. If not, [`INSTALL.md`](INSTALL.md) first.

## 1. Single prompt headless

Make a file called `hello.md`:

```markdown
Write three short sentences about how Atlas Runner captures session data.
```

Run it:

```bash
PROMPT_FILE=hello.md atlas-runner
```

You'll see:

- The live TUI panels render
- Tool calls stream into the events feed
- Token usage updates per message
- Final summary panel appears at completion

After the run, look at `./logs/`:

```bash
ls -la logs/
```

Eight layers per run, plus a `.session` file with the Claude session id and a `.summary.json` with the run summary.

## 2. View the logs

The 8 log files for one run:

| File | What's in it |
|---|---|
| `run-<ts>-prompt.raw.log` | Every byte from `claude` stdout |
| `run-<ts>-prompt.jsonl` | Stream-json events, one JSON object per line |
| `run-<ts>-prompt.events.jsonl` | Normalized event timeline (TUI-derived) |
| `run-<ts>-prompt.tools.csv` | One row per tool call |
| `run-<ts>-prompt.agents.jsonl` | Subagent spawn / result events |
| `run-<ts>-prompt.tokens.csv` | Per-message token usage |
| `run-<ts>-prompt.errors.log` | Anything that looks like an error |
| `run-<ts>-prompt.debug.log` | `claude --debug` stderr noise |
| `run-<ts>-prompt.session` | Captured Claude session id |
| `run-<ts>-prompt.summary.json` | Full run summary |

Useful inspections:

```bash
# Just the tool calls
column -t -s, logs/run-*.tools.csv | head

# Just the agents spawned
jq -c '.' logs/run-*.agents.jsonl

# The session id (one line)
cat logs/run-*.session
```

## 3. Resume an interrupted session

If a run gets interrupted (Ctrl-C, network drop, hit max-turns), the bash trap prints the resume command. Or grab it yourself:

```bash
RESUME_ID=$(cat logs/run-20260519-143412-prompt.session) atlas-runner
```

## 4. Run a 2-step chain

For multi-step work, write a chain runner script. See [`../examples/chain-runner/brand-voice-v1.2-chain.sh`](../examples/chain-runner/brand-voice-v1.2-chain.sh) for a complete example with auto-gates between phases.

The pattern:

```bash
# Step 1
PROMPT_FILE=step1.md RUN_LABEL=chain-step1 atlas-runner

# Auto-gate: did step 1 produce expected output?
grep -q "FAIL" logs/run-*chain-step1.summary.json && { echo "halting"; exit 1; }

# Step 2
PROMPT_FILE=step2.md RUN_LABEL=chain-step2 atlas-runner
```

Declarative YAML chain specs ship in v0.5 — see [`chain-spec.md`](chain-spec.md) for the dialect (target shape).

## 5. Integrate with Anneal

If you use Anneal to plan, point Atlas Runner at the plan directory once `--from-anneal` ships in v1.0:

```bash
atlas-runner --from-anneal ~/Desktop/anneal-runs/temper-20260422-productize-anneal/
```

For v0.1, walk the plan manually and run each phase:

```bash
for phase in ~/Desktop/anneal-runs/temper-20260422-productize-anneal/phase-*.md; do
  PROMPT_FILE="$phase" RUN_LABEL="$(basename "$phase" .md)" atlas-runner || break
done
```

## 6. What to read next

- [`cli-reference.md`](cli-reference.md) — every env var and flag
- [`chain-spec.md`](chain-spec.md) — YAML chain dialect (v0.5 target)
- [`adapter-interface.md`](adapter-interface.md) — how the six built-in adapters work
- [`tui-spec.md`](tui-spec.md) — what each TUI panel shows
- [`../examples/`](../examples/) — runnable examples

## Common follow-up questions

**Q: How do I run without the TUI (CI, scheduled job, background run)?**
A: `NO_TUI=1 atlas-runner` — logs still capture everything, no `rich` dependency needed.

**Q: How do I change the model?**
A: `MODEL=claude-sonnet-4-6 atlas-runner` — see CLI reference for permitted values.

**Q: How do I increase the turn cap?**
A: `MAX_TURNS=500 atlas-runner` — default is 250.

**Q: Where do logs go?**
A: `./logs/` by default. Set `LOG_DIR=/some/path atlas-runner` to redirect.

**Q: Can I run in plan mode (no edits)?**
A: `PERMISSION_MODE=plan atlas-runner` — Claude won't take edit actions.

**Q: How do I add an extra directory for Claude to see?**
A: `ADD_DIRS="/path/one /path/two" atlas-runner` — space-separated.
