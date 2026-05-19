# Installation

Three install paths. Pick the one that matches your workflow.

## Prerequisites

| Required | Version | How to install |
|---|---|---|
| `claude` CLI | latest | <https://docs.claude.com/en/docs/claude-code/quickstart> |
| `python3` | ≥ 3.10 | <https://www.python.org/downloads/> or `brew install python` |
| `jq` | latest | `brew install jq` or `apt install jq` |
| `bash` | ≥ 4 | macOS users on Bash 3.2: `brew install bash` (optional but recommended) |

For the live TUI you'll also need:

| Optional | Version | How |
|---|---|---|
| `rich` (Python) | ≥ 13.7 | bundled with the `[tui]` extra (`pip install 'atlas-runner[tui]'`) or `pip install rich` directly |

## Path 1 — pypi

```bash
pip install atlas-runner            # core + bash CLI
pip install 'atlas-runner[tui]'     # + rich-based live TUI
```

The `atlas-runner` console script lands in your `$PATH` (location depends on your Python install — `which atlas-runner` confirms it).

The `bin/atlas-runner` bash script + `scripts/claude_viz.py` ship inside the wheel and are exposed via the console-script shim in `pyproject.toml`.

## Path 2 — Claude Code plugin

```bash
claude plugin install atlas-runner@withagents
```

Once installed, the plugin registers `/atlas-runner:run` and `/atlas-runner:chain` slash commands inside Claude Code sessions.

## Path 3 — from source

```bash
git clone https://github.com/krzemienski/atlas-runner.git
cd atlas-runner
pip install -e '.[tui]'
```

The `-e` flag installs in editable mode — your local edits take effect without reinstall. Best for contributors.

## Verification

After install, run:

```bash
atlas-runner --help              # confirm CLI on PATH
claude --version                 # confirm claude CLI is reachable
python3 -c "import atlas_runner; print(atlas_runner.__version__)"
                                  # confirm Python package imports
jq --version                     # confirm jq is reachable
```

For a smoke test:

```bash
echo "Say hello in three words." | PROMPT_FILE=- atlas-runner
```

You should see the live TUI come up. After completion, check `./logs/run-*.session` for the captured session id.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `command not found: atlas-runner` | console script not in PATH | check `pip show -f atlas-runner` for the install location |
| `claude_viz.py not found` | viz path mis-resolution | set `VIZ=/path/to/scripts/claude_viz.py` explicitly |
| `claude: command not found` | Claude Code CLI not installed | install per <https://docs.claude.com/en/docs/claude-code/quickstart> |
| `jq: command not found` | jq missing | `brew install jq` or `apt install jq` |
| `ModuleNotFoundError: No module named 'rich'` | TUI extra not installed | `pip install 'atlas-runner[tui]'` or `pip install rich` |
| TUI shows but no events | wrong `claude` version | upgrade `claude` to latest |

Deeper recovery: see [`troubleshooting.md`](troubleshooting.md).

## Uninstall

```bash
pip uninstall atlas-runner       # if installed via pypi
claude plugin uninstall atlas-runner    # if installed as plugin
```

The 8 log layers under `./logs/` (or your `LOG_DIR`) are not removed by uninstall. Delete them manually if you want a clean slate.

## What's next

Read [`QUICKSTART.md`](QUICKSTART.md) for the five-minute tour.
