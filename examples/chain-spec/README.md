# Chain-spec examples

Three example YAML chain specs covering the v1.0 dialect.

| File | What it shows |
|---|---|
| [`single-shot.yaml`](single-shot.yaml) | The minimal valid chain — one step, no gates |
| [`sequential-4-step.yaml`](sequential-4-step.yaml) | Four sequential steps with `file_does_not_match` gates |
| [`with-conditional-gate.yaml`](with-conditional-gate.yaml) | All four v1.0 gate types in one chain |

## Running

Once Atlas Runner is installed (see [`../../docs/INSTALL.md`](../../docs/INSTALL.md)):

```bash
atlas-runner chain examples/chain-spec/sequential-4-step.yaml
```

Override `default_max_turns` per-step with `max_turns:` on the step. Override the chain spec's adapter detection with `--adapter chain-spec`.

## Dialect reference

The full YAML chain-spec dialect is documented at [`../../docs/chain-spec.md`](../../docs/chain-spec.md). The dialect is Atlas-Runner-native (not derived from GitHub Actions / Tekton / Argo) and intentionally minimal.

## Real-world example

The [`../prompt-chains/brand-voice-v1.2/`](../prompt-chains/brand-voice-v1.2/) directory holds a four-prompt chain that produced the brand-voice v1.2 work in the source project. The [`../chain-runner/brand-voice-v1.2-chain.sh`](../chain-runner/brand-voice-v1.2-chain.sh) bash wrapper is the v0.1 equivalent of what a YAML chain spec drives in v1.0.
