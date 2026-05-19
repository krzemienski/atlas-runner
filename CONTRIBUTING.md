# Contributing to Atlas Runner

Thanks for thinking about contributing. Atlas Runner is small on purpose — the runtime layer should not grow into a planner, a validator, or a consensus engine. The contribution paths below honor that.

## Validation discipline (read this first)

Atlas Runner inherits the validation discipline of the WithAgents product family. Three rules govern every contribution:

1. **No mocks.** If you want to prove a change works, run the real bash CLI against a real prompt and capture the resulting 8 log layers. The logs are the audit trail.
2. **No test files.** No `*.test.*`, no `*_test.*`, no `*.spec.*`, no in-memory fakes, no fixture servers. The runtime executes `claude -p` against real Anthropic API endpoints; faking that surface produces tests that confirm the fake, not the runtime.
3. **Evidence or it didn't happen.** Every completion claim in a PR description cites specific evidence: a session id, a log file path, a screenshot, a curl response body. Not "looks good to me," not "ran locally."

Full reasoning: [`docs/validation-strategy.md`](docs/validation-strategy.md).

If you find yourself reaching for a mock or a test file, the right response is to look at the 8 log layers Atlas Runner produces and ask which layer would prove the change. That is the evidence. Capture it. Cite it.

## Where contributions land

| Path | What goes here |
|---|---|
| `bin/atlas-runner` | The bash CLI. Behavioral changes need backward-compatible env vars + a CHANGELOG entry |
| `scripts/claude_viz.py` | The TUI. Visual changes need a screenshot in the PR description |
| `src/atlas_runner/` | Python package (v1.0 milestone) — accepting contributions toward the v1.0 contract |
| `src/atlas_runner/adapters/` | New adapter? Read [`docs/adapter-interface.md`](docs/adapter-interface.md) first. Common path for contributors |
| `examples/` | Real-world example chains, chain specs, Python API usage |
| `docs/` | Engineering docs — keep them in sync with code changes |
| `docs/adr/` | New ADR for any decision that changes the contract |

## Adapter contributions

Adapters are the most common contribution path. The interface is small (`detect` + `to_chain`), the registration is one entry, and v1.0 ships six built-in adapters with deliberate gaps left for community-contributed ones in v1.x. Deferred adapters that are explicitly wanted:

- `ralph-loop` — for Ralph-style self-referential loops
- `oh-my-claudecode-autopilot` — for OMC's autopilot config
- `kiro` — for the kiro convention
- `spec-kit` — for the spec-kit convention

Per [`DECISIONS-LOCKED.md`](DECISIONS-LOCKED.md) Q7, Q8, Q11 — these are sequenced after the v1.1 repo cutover. If you want to ship one earlier, open an issue first to confirm interface stability.

## Workflow

### Issues

- **Bug?** Open an issue. Include: command run, env vars set, full log of `<run-id>.errors.log`, OS + Python version, `claude --version`.
- **Feature request?** Check [`DECISIONS-LOCKED.md`](DECISIONS-LOCKED.md) follow-up registry first. Many features are deliberately scoped to v1.x or v2.0.
- **Question?** Discussions tab, not issues.

### Pull requests

1. Branch from `main`. Branch name follows `<type>/<short-description>` per Conventional Commits prefixes.
2. One logical change per PR. Split refactors from feature work. Split bash changes from Python changes when feasible.
3. Conventional Commits in the commit messages:
   - `feat:` new capability
   - `fix:` bug fix
   - `docs:` documentation only
   - `refactor:` no behavior change
   - `chore:` build, deps, tooling
4. PR description hits every line of [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md) (when added in v0.5).
5. Evidence section is mandatory. Cite specific files, sessions, or screenshots.

### PR gates

A PR cannot merge until all gates pass:

| Gate | Check | Where |
|---|---|---|
| Bash syntax | `bash -n bin/atlas-runner` and any modified examples | Local + CI |
| Python lint | `ruff check src/` | Local + CI |
| Python type-check | `mypy src/` | Local + CI |
| Plugin manifest | `python3 -c "import json; json.load(open('.claude-plugin/plugin.json'))"` | Local + CI |
| `pyproject.toml` parses | Build the package locally | Local + CI |
| Functional evidence | A run of the affected surface with logs attached | PR description |
| Code review | At least one approving review from a maintainer | GitHub branch protection |

CI is GitHub Actions. v0.1 CI config lands with the v1.0 milestone PR.

## Voice + tone

Docs and PR descriptions follow the [WithAgents brand voice](https://withagents.dev). Practical rules:

- First-person where natural. "I built this because..."
- Number-anchored claims. Cite session ids, log line counts, file paths.
- Em-dashes max two per paragraph.
- Sentence case for headings.
- No marketing fluff. The reader has receipts; the writer should too.

Forbidden phrases (incomplete list, the rest is enforced by the pipeline upstream when those tools land): "delve into", "leverage" as a verb, "groundbreaking", "synergy", "in today's world".

## Adapter spec for a new convention

If you're adding an adapter for a prompt convention not yet covered:

1. Implement the two-method `Adapter` protocol from [`src/atlas_runner/adapters/base.py`](src/atlas_runner/adapters/base.py).
2. `detect(input_path)` returns `True` only when the input is unambiguously yours. Filesystem-only checks; no parsing.
3. `to_chain(input_path)` produces a `Chain` ready for the core runtime.
4. Register in `src/atlas_runner/adapters/__init__.py`.
5. Add an entry to the table in [`docs/adapter-interface.md`](docs/adapter-interface.md).
6. Add a runnable example under `examples/`.
7. Open the PR. Evidence: one real run that uses your adapter, with `.summary.json` attached.

## Reviewer guidance

Reviewers look for:

- Surface area kept small. Atlas Runner is a runtime; resist scope creep.
- Backward compatibility on the bash CLI env-var contract.
- Adapter interface stability — every adapter change ripples through every adapter.
- Validation evidence cited correctly.

## License

By contributing, you agree your contribution will be licensed under the MIT License — same as the rest of the project. See [`LICENSE`](LICENSE).

## Code of conduct

[`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md). Contributor Covenant 2.1.

## Security

Found a vulnerability? Don't open a public issue. See [`SECURITY.md`](SECURITY.md) for the disclosure process.
