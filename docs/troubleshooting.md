# Troubleshooting

Common failures and recovery procedures. Organized by symptom.

## Install issues

### `command not found: atlas-runner`

The console script didn't land on your `$PATH`.

```bash
pip show -f atlas-runner | grep atlas-runner
# Look for the bin/atlas-runner path
```

Add the printed directory to your `$PATH`, or invoke via `python3 -m atlas_runner.cli`.

### `claude: command not found`

The Claude Code CLI is not installed. Atlas Runner is a wrapper — it does not include `claude`. Install per <https://docs.claude.com/en/docs/claude-code/quickstart>.

### `jq: command not found`

```bash
brew install jq                  # macOS
sudo apt install jq              # Debian/Ubuntu
sudo dnf install jq              # Fedora
```

### `ModuleNotFoundError: No module named 'rich'`

The TUI requires `rich`. Either install the optional extra:

```bash
pip install 'atlas-runner[tui]'
```

Or run with the TUI disabled:

```bash
NO_TUI=1 atlas-runner
```

## Runtime issues

### TUI shows but no events stream

`claude` may be running with the wrong output format or an old version.

Check:

```bash
claude --version
```

Upgrade if you're behind. Atlas Runner expects `--output-format stream-json --include-partial-messages` (passed automatically).

### Session id not captured

The `<run-id>.session` file is empty. Means `claude` did not emit a `system.init` event with a session id. Common causes:

- Authentication failure (check `claude` is logged in)
- Network blocked
- `claude` exited before the prompt streamed back

Inspect `<run-id>.raw.log` — if it's empty, the `claude` process never started. If it has content but no `system.init`, the auth or network is suspect.

### MCP tool timeouts

`atlas-runner` sets `MCP_TIMEOUT=600000` (10 minutes) by default for long-running tools (Playwright, simctl, repomix on large repos). If you hit timeouts anyway:

```bash
MCP_TIMEOUT=1200000 atlas-runner    # 20 minutes
```

For genuinely unbounded operations, that's a workflow design issue — split into shorter steps and gate between them.

### Resume fails

```
Error: session not found
```

The session may have expired on Anthropic's side, or the captured id is stale. Sessions are not eternal. Start a new run.

### Log files grow unboundedly

`<run-id>.raw.log` and `<run-id>.debug.log` capture everything verbatim, including verbose debug output. For long runs, expect MBs to GBs per layer.

Set `LOG_DIR` to a path on a drive with capacity, or rotate / compress old logs:

```bash
find logs/ -mtime +7 -name "run-*.raw.log" -exec gzip {} \;
```

## TUI issues

### TUI renders garbled

Your terminal is below the 100x40 minimum. Resize, or run with `NO_TUI=1`.

### TUI hangs on exit

Sometimes `rich` doesn't restore the terminal cleanly on Ctrl-C. Recover:

```bash
reset
```

Or:

```bash
stty sane
clear
```

### `osascript` notifications spam macOS Notification Center

```bash
QUIET_MAC=1 atlas-runner
```

Suppresses both the notification and the `say` voice announcement.

## Chain runner issues

### Chain halts mid-way with `SUMMARY.md not created`

The prompt completed without writing `SUMMARY.md`. The chain runner expects each step to write a `SUMMARY.md` (the meta-prompts convention). Either:

- Update the prompt to produce `SUMMARY.md`
- Remove the auto-gate that checks for it
- Use a different gate type (file_exists for a different artifact)

### Chain proceeds despite an obvious failure

Auto-gates check `SUMMARY.md` for a "FAIL" string by default. If the step failed but `SUMMARY.md` says "PASS", the gate passes. Use stricter gates:

```yaml
gate:
  type: exit_code_zero        # only proceeds on exit 0
```

Or:

```yaml
gate:
  type: summary_field_equals  # explicit field match
  field_name: status
  expected: PASS
```

## Python package issues

### `NotImplementedError: ... ships in v1.0`

You're calling a Python API method on the v0.1 skeleton. v0.1 ships the bash runtime as production; the Python API contract lands in v1.0. Use the bash CLI in the meantime, or contribute the implementation per [`../CONTRIBUTING.md`](../CONTRIBUTING.md).

### Adapter import fails

Each adapter module needs to import cleanly even when not yet implemented. If you hit an `ImportError` on one of the six built-in adapters, file an issue with the full traceback.

## Plugin marketplace issues

### `claude plugin install` fails

```bash
claude plugin marketplace list
```

If `withagents` isn't listed, add it:

```bash
claude plugin marketplace add withagents
```

Then retry the install.

## Getting unstuck

If none of the above match:

1. Capture the full `<run-id>.errors.log`, `<run-id>.debug.log` (last 200 lines), and `<run-id>.raw.log` (first + last 100 lines)
2. Capture `claude --version` and `python3 --version`
3. Capture the exact env vars you set
4. Open an issue with all of the above attached

Per [`../CONTRIBUTING.md`](../CONTRIBUTING.md): evidence accelerates resolution.
