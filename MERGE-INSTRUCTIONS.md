# Merge instructions — staging → /Users/nick/Desktop/atlas/

This directory (`.staging-atlas-extract/`) holds the complete Atlas Runner repo tree. You already moved the three PRD files (`PRD.md`, `PRD-SUMMARY.md`, `DECISIONS-LOCKED.md`) into `/Users/nick/Desktop/atlas/`. Everything else lives here.

## One-shot copy

```bash
cp -R /Users/nick/Desktop/blog-series/.staging-atlas-extract/* /Users/nick/Desktop/atlas/
cp /Users/nick/Desktop/blog-series/.staging-atlas-extract/.gitignore /Users/nick/Desktop/atlas/.gitignore
cp -R /Users/nick/Desktop/blog-series/.staging-atlas-extract/.claude-plugin /Users/nick/Desktop/atlas/.claude-plugin
```

The first command copies all visible files. The second and third copy the dotfile + dot-directory (which `cp -R *` misses).

## What overwrites what

The staging tree includes updated copies of `PRD.md`, `PRD-SUMMARY.md`, and `DECISIONS-LOCKED.md`. The `cp -R` overwrites the versions already in `/Users/nick/Desktop/atlas/`. That's intentional — the staged versions have updated cross-references (relative paths self-contained inside atlas/) and the staging PRD has been updated to remove `../../scripts/headless/` paths.

If you want to keep the originals, diff first:

```bash
diff /Users/nick/Desktop/atlas/PRD.md /Users/nick/Desktop/blog-series/.staging-atlas-extract/PRD.md
```

## After copy: initialize git

```bash
cd /Users/nick/Desktop/atlas
git init
git add .
git status   # sanity check
git commit -m "feat: initial extraction from blog-series/ at v0.1.0"
```

Then create the GitHub repo and push:

```bash
gh repo create krzemienski/atlas-runner --public --source=. --remote=origin
git push -u origin main
```

## Verification checklist

After copy, run from `/Users/nick/Desktop/atlas/`:

```bash
# Structure
test -f bin/atlas-runner && echo "✓ bin/atlas-runner"
test -f scripts/claude_viz.py && echo "✓ scripts/claude_viz.py"
test -f pyproject.toml && echo "✓ pyproject.toml"
test -f .claude-plugin/plugin.json && echo "✓ plugin manifest"
test -f LICENSE && echo "✓ LICENSE"
test -f README.md && echo "✓ README.md"

# Syntax
bash -n bin/atlas-runner && echo "✓ bin/atlas-runner syntax OK"
python3 -m py_compile scripts/claude_viz.py && echo "✓ claude_viz.py compiles"
python3 -c "import json; json.load(open('.claude-plugin/plugin.json'))" && echo "✓ plugin.json valid"

# No blog-series references leaked
grep -r "blog-series" . --exclude-dir=.git 2>/dev/null | head
# (should return empty)

# No old path references
grep -r "scripts/headless" . --exclude-dir=.git --exclude-dir=examples 2>/dev/null | head
# (should return empty)
```

## What's in the box

Already complete:

- `bin/atlas-runner` — bash CLI (production)
- `scripts/claude_viz.py` — Python TUI visualizer
- `pyproject.toml` — PEP 621 metadata, MIT license, Python ≥ 3.10
- `.claude-plugin/{plugin,marketplace}.json` — Claude Code plugin manifests
- `LICENSE` (MIT) · `.gitignore` · `CHANGELOG.md`
- `README.md` · `CONTRIBUTING.md` · `SECURITY.md` · `CODE_OF_CONDUCT.md`
- `PRD.md` · `PRD-SUMMARY.md` · `DECISIONS-LOCKED.md`
- `src/atlas_runner/` — 16-file Python package skeleton (imports clean; methods raise `NotImplementedError` pointing to v1.0)
- `examples/chain-runner/` — bash chain runner example + historical caller
- `examples/chain-spec/` — three YAML chain spec examples + README
- `examples/python-api/` — three Python API examples + README
- `examples/prompt-chains/brand-voice-v1.2/` — four real-world prompt chain files
- `tools/README.md` — placeholder for future tooling

Stubs that need fleshing out (in order of priority):

- `docs/SYSTEM-DESIGN.md`
- `docs/ARCHITECTURE.md`
- `docs/INSTALL.md`
- `docs/QUICKSTART.md`
- `docs/cli-reference.md`
- `docs/python-api.md`
- `docs/chain-spec.md`
- `docs/adapter-interface.md`
- `docs/tui-spec.md`
- `docs/security-model.md`
- `docs/validation-strategy.md`
- `docs/troubleshooting.md`
- `docs/adr/README.md` + 10 ADRs (`0001-name-atlas-runner.md` through `0010-anneal-integration.md`)

Each stub has section headers + one-paragraph descriptions sourced from the PRD and DECISIONS-LOCKED.md. They're scaffolding — the spec is in the PRD; the docs translate the spec into reference material.

## What got removed from blog-series

The original `scripts/headless/` directory in blog-series stays — the v0.1 Atlas Runner code is a copy, not a move. You can delete blog-series's copy later (per DECISIONS-LOCKED.md S4, the in-repo `tools/atlas-runner/` will be archived at v1.1 cutover — for this extraction, we're going direct to standalone repo, so the archive happens to the original `scripts/headless/`).

When ready:

```bash
cd /Users/nick/Desktop/blog-series
mkdir -p .archive/extracted-products
git mv scripts/headless .archive/extracted-products/atlas-runner-pre-v1.1
git mv run-iter-9.sh .archive/extracted-products/atlas-runner-pre-v1.1/run-iter-9.sh
echo "$(date '+%Y-%m-%d')	scripts/headless/	.archive/extracted-products/atlas-runner-pre-v1.1/	Atlas Runner extracted to standalone repo" >> .archive/MANIFEST.md
git commit -m "chore: archive scripts/headless after Atlas Runner repo extraction"
```

## After-merge cleanup of this staging directory

Once you've copied and verified:

```bash
rm -rf /Users/nick/Desktop/blog-series/.staging-atlas-extract
```

The staging directory is a working area, not a tracked artifact. It's gitignored (`.staging-*` pattern not currently excluded, but the directory is local-only).

## Three follow-ups before you push to GitHub

1. **Confirm pypi slug availability** — search [pypi.org](https://pypi.org/project/atlas-runner/) for `atlas-runner`. If taken, fall back to `wa-atlas-runner` per DECISIONS-LOCKED.md Q2.
2. **Add a screenshot of the TUI to README.md** — the README currently has an ASCII banner; a real screenshot is stronger. Capture from a real run via `bin/atlas-runner` against any prompt file.
3. **Open the GitHub repo** — `gh repo create krzemienski/atlas-runner --public`. Then push.

That's it. The standalone repo is ready.
