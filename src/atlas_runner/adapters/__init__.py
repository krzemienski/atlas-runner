"""Adapters — translate convention-specific inputs into core types.

Adapters are the surface where prompt-convention knowledge lives. The core
:class:`atlas_runner.Runner` and :class:`atlas_runner.Chain` are format-agnostic;
adapters know how to read a particular convention's directory structure or
file format and produce :class:`Step` and :class:`Gate` objects.

v1.0 ships six built-in adapters:

- :mod:`raw_prompt_file` — any prompt file at any path
- :mod:`chain_spec` — declarative YAML chain spec (the canonical format)
- :mod:`withagents_prompts` — the ``.prompts/{N}-{topic}-{purpose}/`` convention
- :mod:`create_meta_prompts` — the anthropic-skills:create-meta-prompts output
- :mod:`stdin` — piped input (single prompt or chain spec)
- :mod:`anneal` — Anneal plan directory ingestion

Deferred to v1.x: ``ralph_loop``, ``oh_my_claudecode_autopilot``, ``kiro``,
``spec_kit``.

See:
    - docs/adapter-interface.md — full adapter contract + how to write a new one
    - PRD §11 (Q11 lock — adapter ship list)
"""

from atlas_runner.adapters.base import Adapter, AdapterError

__all__ = ["Adapter", "AdapterError"]
