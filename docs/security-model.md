# Security model

Threat model, permission defaults, secret handling, and the boundaries Atlas Runner enforces.

## Trust model

| Party | Trust level | What they can do |
|---|---|---|
| The user (you) | Fully trusted | Configure env vars, point Atlas Runner at any prompt file |
| `claude` CLI | Trusted upstream | Authentication, tool execution, MCP integration |
| Anthropic API | Trusted upstream | The model itself, the network endpoint |
| Prompt files | Untrusted by default | Content is sent to `claude -p`; tooling executes based on it |
| MCP servers | Trusted via user's `claude` config | Out of Atlas Runner scope; user's responsibility |
| Output artifacts | Trust depends on origin | Outputs of `claude -p` runs; treat as machine-generated content |

Atlas Runner does not add new trust boundaries. It runs `claude` with the env you configure and captures what comes back. The security posture is upstream's.

## Permission modes

The `PERMISSION_MODE` env var maps directly to `claude --permission-mode`. Four values:

| Mode | Behavior | When to use |
|---|---|---|
| `acceptEdits` (default) | Auto-accepts file edits within the working directory | Trusted prompts where you want hands-off operation |
| `default` | Prompts interactively for risky operations | Interactive sessions |
| `plan` | Read-only; no file edits, no execution | Analysis, exploration, prompts you don't fully trust |
| `bypassPermissions` | All operations auto-approved | Background runs in isolated environments only |

**Default to `plan` for any prompt from an untrusted source.** The default of `acceptEdits` is a v0.1 choice driven by the in-repo authoring workflow that produced the pattern. For production-grade unattended runs, downgrade to `plan` and audit the resulting evidence before re-running with edit permissions.

## Secret handling

| Where secrets might appear | Atlas Runner's handling |
|---|---|
| Env vars set when invoking `atlas-runner` | Not logged; only `MODEL`, `MAX_TURNS`, etc. land in banner output |
| Prompt file contents | Sent verbatim to `claude -p`; logs capture everything |
| Tool inputs in stream-json | Captured in `<run-id>.tools.csv` `input_preview` column |
| Tool outputs in stream-json | Captured in `<run-id>.raw.log` and `<run-id>.jsonl` |
| Assistant message content | Captured in `<run-id>.raw.log` and `<run-id>.jsonl` |

**The log layers will capture secrets that appear in the stream.** If your prompt file contains a token, an API key, or a credential, that string will end up in `<run-id>.raw.log` and `<run-id>.jsonl`. If a tool input echoes a secret, the `tools.csv` `input_preview` column will hold the first 60 chars of it.

### Log redaction guidelines

Three layers of defense:

1. **Don't put secrets in prompt files.** If `claude` needs a secret, source it from the environment via the prompt referencing an env var name, not the value.
2. **Set `LOG_DIR` to a directory outside any repo or sync surface.** The shipped `.gitignore` excludes `logs/`, but redirect to `/var/log/atlas/` or similar for production.
3. **Post-process logs for redaction if they're shared.** A future `tools/log-redactor.py` is on the candidate list; until then, `sed` patterns work.

## Network egress

Atlas Runner itself opens zero network sockets. Network egress happens via:

| Component | Egress | Destination |
|---|---|---|
| `claude` CLI | API requests | `api.anthropic.com` (Claude API) |
| MCP servers (user-configured) | Varies | Per the user's MCP server configuration |
| Future Anthropic CLI features | Inherited from upstream | — |

No telemetry to Atlas Runner servers. There is no Atlas Runner server. v1.0 is local-only per `../DECISIONS-LOCKED.md` Q10 + S1.

## Filesystem boundaries

| Surface | Atlas Runner accesses |
|---|---|
| `$PROMPT_FILE` | Read once at start |
| `$LOG_DIR` | Write 8 log layers + session + summary |
| `$PROJECT_DIR` | Passed to `claude --add-dir`; `claude` decides what to read/edit |
| `$ADD_DIRS` (extra) | Passed to `claude --add-dir`; same |
| `$VIZ` | The TUI script; read-only |

Atlas Runner does not read or write anywhere else. The bash driver is auditable end-to-end at [`../bin/atlas-runner`](../bin/atlas-runner) (233 lines).

## What `claude` does with permission

When `PERMISSION_MODE=acceptEdits`:

- Edits within `$PROJECT_DIR` and `$ADD_DIRS` paths: auto-approved
- File writes within those paths: auto-approved
- Bash commands: subject to `claude`'s own command policy (upstream of Atlas Runner)
- MCP tool calls: subject to the MCP server's own permission model

When `PERMISSION_MODE=plan`:

- Reads: allowed
- Writes/edits: blocked
- Bash commands: blocked
- MCP tool calls: read-only ones allowed (e.g., search), write ones blocked

The exact behavior is upstream of Atlas Runner — confirm against `claude`'s own docs for the version you have installed.

## Supply chain

| Surface | v1.0 posture | v1.x plan |
|---|---|---|
| pypi package | Signed with sigstore; published from the canonical repo | Reproducible builds via PEP 517 + uv |
| Claude Code plugin | Hosted on the `withagents` marketplace; manifest checksum displayed at install | Same |
| `bin/atlas-runner` bash | Read-only after install; checksum verified at update time | Same |
| `scripts/claude_viz.py` | Same | Same |
| Dependencies | `pyyaml` (core), `rich` (optional [tui]) | Pinned to minor versions in `pyproject.toml` |
| Dev dependencies | `ruff`, `mypy` | Pinned similarly |

The supply chain hardening sequence is captured in the follow-up registry in `../DECISIONS-LOCKED.md` (PYPI-001, related items).

## Threat scenarios

### Malicious prompt file triggers unintended edits

**Threat.** A prompt file fetched from a non-trusted source contains instructions that, when `claude` runs with `acceptEdits`, modify files outside the user's intent.

**Mitigation.**
- Default to `PERMISSION_MODE=plan` for prompts of unknown provenance
- Restrict `$PROJECT_DIR` and `$ADD_DIRS` to the minimum necessary scope
- Review `<run-id>.tools.csv` for unexpected `Write` / `Edit` invocations

### Secrets leak into logs

**Threat.** A prompt or a tool input contains a credential; the credential lands in `<run-id>.raw.log` or `<run-id>.tools.csv`.

**Mitigation.**
- Set `$LOG_DIR` to a non-synced, non-tracked directory
- Don't embed credentials in prompt files
- Post-process logs before sharing
- Add aggressive `.gitignore` patterns for `$LOG_DIR`

### Session id capture leaks

**Threat.** The `<run-id>.session` file contains a Claude session id that could be used to impersonate the session.

**Mitigation.**
- The session file is local-only; never transmitted
- File permissions: shipped default is 0644 (readable by owner); restrict to 0600 if needed via `umask 077` before the run
- Treat the session id with the same care as an API key

### Compromised MCP server in user's claude config

**Threat.** A maliciously configured MCP server in the user's `claude` config receives tool calls Atlas Runner triggers via `claude`.

**Mitigation.** Out of Atlas Runner scope. The MCP threat model lives in `claude`'s own security model. Atlas Runner inherits whatever posture `claude` enforces.

### Compromised pypi package

**Threat.** A typo-squat or compromised pypi release of `atlas-runner` lands malicious code on a user's system.

**Mitigation.**
- pypi published only from the canonical GitHub repo
- Sigstore signing planned for v1.1 (follow-up item)
- Users should pin to known-good versions: `pip install 'atlas-runner==0.1.0'`

## Reporting vulnerabilities

See [`../SECURITY.md`](../SECURITY.md). Do not file a public issue.

## What's deliberately out of scope

| Concern | Why out of scope |
|---|---|
| Authentication / authorization for hosted mode | Hosted mode is deferred to v2.x; revisit threat model when revived |
| Multi-tenancy isolation | No multi-tenant surface in v1.0 |
| Audit log integrity (tamper-evident logs) | Local-only logs; user owns the disk |
| Encryption at rest of log files | Out of scope; user enables FDE at the OS level if needed |
| Network proxy / firewall integration | Inherited from `claude` and OS |

## Cross-references

- [`../SECURITY.md`](../SECURITY.md) — disclosure policy
- [`../DECISIONS-LOCKED.md`](../DECISIONS-LOCKED.md) Q10, S1 — local-only and no-telemetry locks
- [`validation-strategy.md`](validation-strategy.md) — how the 8 log layers serve as audit trail
- `claude` CLI security docs (upstream)
