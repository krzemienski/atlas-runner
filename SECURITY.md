# Security policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes (current) |
| < 0.1.0 | No (pre-release) |

Once v1.0 ships, this table will pin the supported window to the latest major version plus one. Older majors fall out of support six months after the next major lands.

## Reporting a vulnerability

**Do not open a public issue for a security vulnerability.** Public issue trackers are indexed by search engines; a public vulnerability disclosure before a fix is available exposes every Atlas Runner user.

Instead, email `krzemienski@gmail.com` with:

- A description of the issue
- The affected version(s)
- A minimal reproduction (command + env vars + expected vs observed)
- Your suggested severity (informational, low, medium, high, critical)
- Whether you want to be credited in the fix announcement

You will receive an acknowledgement within 72 hours. If you don't, escalate by opening a GitHub Discussion titled "Security inquiry — awaiting response" without disclosing the issue itself.

## Disclosure timeline

| Phase | Duration | What happens |
|---|---|---|
| Acknowledgement | ≤ 72 hours | Confirm receipt; assign severity |
| Investigation | ≤ 14 days for medium and below; ≤ 7 days for high; ≤ 48 hours for critical | Reproduce, scope blast radius, design fix |
| Fix in private | Variable | Fix lands on a private branch; no public commits referencing the issue |
| Coordinated disclosure | When fix is ready | Release the fix; publish a GitHub Security Advisory; credit the reporter (if they opted in) |

If the issue is in a dependency rather than Atlas Runner itself, the timeline extends to match the upstream's disclosure process.

## Threat model summary

The full threat model lives in [`docs/security-model.md`](docs/security-model.md). The short version:

| Surface | Attack | Mitigation in v1.0 |
|---|---|---|
| `claude -p` permission mode | Malicious prompt triggers unintended file edits | Default `acceptEdits` — user opts into broader modes explicitly; `--permission-mode plan` for high-risk runs |
| Log fan-out | Secrets in stream-json leak to disk | Log redaction guidelines in `docs/security-model.md` §"Log redaction"; user controls log location |
| Session id capture | Captured session id is sensitive | Session id is local-only; never transmitted; user owns the `.session` file |
| MCP server interactions | Compromised MCP server in the user's claude config | Out of Atlas Runner scope — relies on Claude Code's own MCP security model |
| pypi supply chain | Malicious package on pypi pretending to be `atlas-runner` | Reproducible builds + sigstore signing planned for v1.1 (per follow-up registry SH-04 — confirm naming when filed) |
| Plugin marketplace | Compromised plugin install | Relies on Claude Code's plugin verification |
| Hosted mode | None in v1.0 | Hosted mode deferred to v2.x; revisit threat model when revived (per Q10 lock) |
| Telemetry | None in v1.0 | No remote telemetry; all logs local (per S1 lock) |

## What Atlas Runner does NOT do

- It does not send your prompts anywhere except to the Anthropic API (via `claude -p`). The 8 log layers are local files.
- It does not phone home. No usage analytics, no error reporting, no version pings. The Anthropic API may have its own telemetry — that is upstream of Atlas Runner.
- It does not store credentials. `claude` CLI authentication is upstream.
- It does not modify your environment outside the explicit log directory and the prompt file you point at it.

## Hardening guidance

For production-grade headless runs (CI, scheduled jobs, unattended scripts):

1. Set `PERMISSION_MODE=plan` for any run that doesn't need file edits.
2. Set `LOG_DIR` to a path outside your repo, in a directory the rest of your tooling treats as ephemeral.
3. Add `logs/` to your `.gitignore` (the shipped `.gitignore` already does this).
4. Set `MAX_TURNS` to a known bound. Unbounded runs are a cost risk.
5. Capture the session id in your CI artifacts; do not log it to stdout.
6. Audit `<run-id>.tools.csv` for unexpected tool invocations — the CSV is grep-friendly.

## Past advisories

None yet. This section will populate as advisories ship.
