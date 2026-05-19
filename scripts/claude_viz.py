#!/usr/bin/env python3
"""
claude_viz.py — extreme-logging visualizer for `claude -p --output-format stream-json`.

Reads stream-json from stdin line-by-line. Renders a live TUI dashboard via rich
(turn counter, recent tool calls, subagent activity, token usage, errors) AND
writes 6 structured log files keyed off the run-id:

  <run-id>.events.jsonl   NDJSON — every event normalized + timestamped
  <run-id>.tools.csv      RFC4180 — every tool call with duration + previews
  <run-id>.agents.jsonl   NDJSON — every subagent spawn / result / completion
  <run-id>.tokens.csv     RFC4180 — per-turn usage + cumulative
  <run-id>.errors.log     timestamped lines for any error-shaped event
  <run-id>.summary.json   final aggregate written on EOF

Designed to never crash on malformed input — any line that doesn't parse as JSON
is logged as a parse_error event and processing continues. Designed to handle
partial deltas, mid-stream tool fanout, and subagent recursion.

Usage (via run-claude.sh):
  python3 claude_viz.py --max-turns 250 --log-dir ./logs --run-id run-XXX

Standalone:
  cat some.jsonl | python3 claude_viz.py --no-tui --run-id replay --log-dir /tmp

Requires: python3 >= 3.9, rich (install: pip3 install --user rich).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import signal
import sys
import time
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

# --- rich is optional when --no-tui ---
try:
    from rich.console import Console, Group
    from rich.live import Live
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    from rich.layout import Layout
    from rich.progress import BarColumn, Progress, TextColumn
    HAS_RICH = True
except ImportError:
    HAS_RICH = False


# ============================================================
# helpers
# ============================================================

def iso_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def epoch_ms() -> int:
    return int(time.time() * 1000)


def truncate(s: str, n: int = 200) -> str:
    if s is None:
        return ""
    s = str(s).replace("\n", "\\n")
    return s if len(s) <= n else s[: n - 1] + "…"


def safe_get(d: dict, *keys, default=None) -> Any:
    """Walk nested keys; return default if any step missing."""
    cur = d
    for k in keys:
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        elif isinstance(cur, list) and isinstance(k, int) and 0 <= k < len(cur):
            cur = cur[k]
        else:
            return default
    return cur


# ============================================================
# state
# ============================================================

@dataclass
class ToolCall:
    call_id: str
    name: str
    started_at_ms: int
    started_at_iso: str
    input_preview: str
    ended_at_ms: Optional[int] = None
    ended_at_iso: Optional[str] = None
    duration_ms: Optional[int] = None
    result_preview: Optional[str] = None
    status: str = "running"  # running | ok | error | unknown
    is_error: bool = False


@dataclass
class AgentLifecycle:
    agent_id: str
    name: Optional[str] = None
    subagent_type: Optional[str] = None
    started_at_ms: int = 0
    started_at_iso: str = ""
    ended_at_ms: Optional[int] = None
    ended_at_iso: Optional[str] = None
    duration_ms: Optional[int] = None
    status: str = "running"
    result_preview: Optional[str] = None
    description: Optional[str] = None


@dataclass
class RunState:
    run_id: str
    log_dir: Path
    max_turns: int
    started_at_ms: int = field(default_factory=epoch_ms)
    started_at_iso: str = field(default_factory=iso_now)

    session_id: Optional[str] = None
    model: Optional[str] = None
    cwd: Optional[str] = None
    permission_mode: Optional[str] = None

    turn_count: int = 0
    line_count: int = 0
    parse_error_count: int = 0

    tool_calls: dict[str, ToolCall] = field(default_factory=dict)
    tool_counts: Counter = field(default_factory=Counter)
    tool_recent: deque = field(default_factory=lambda: deque(maxlen=20))

    agents: dict[str, AgentLifecycle] = field(default_factory=dict)
    agent_recent: deque = field(default_factory=lambda: deque(maxlen=20))

    cumulative_input_tokens: int = 0
    cumulative_output_tokens: int = 0
    cumulative_cache_read_tokens: int = 0
    cumulative_cache_creation_tokens: int = 0
    cumulative_cost_usd: float = 0.0

    errors: deque = field(default_factory=lambda: deque(maxlen=50))
    error_count: int = 0

    last_assistant_text: deque = field(default_factory=lambda: deque(maxlen=5))


# ============================================================
# log writers
# ============================================================

class LogWriters:
    def __init__(self, log_dir: Path, run_id: str):
        self.log_dir = log_dir
        self.run_id = run_id
        self.events_path = log_dir / f"{run_id}.events.jsonl"
        self.tools_path = log_dir / f"{run_id}.tools.csv"
        self.agents_path = log_dir / f"{run_id}.agents.jsonl"
        self.tokens_path = log_dir / f"{run_id}.tokens.csv"
        self.errors_path = log_dir / f"{run_id}.errors.log"
        self.summary_path = log_dir / f"{run_id}.summary.json"

        log_dir.mkdir(parents=True, exist_ok=True)

        # Open append-mode handles for streaming writes
        self.events_f = self.events_path.open("a", encoding="utf-8")
        self.agents_f = self.agents_path.open("a", encoding="utf-8")
        self.errors_f = self.errors_path.open("a", encoding="utf-8")

        # CSV writers — write header if file is empty
        self.tools_f = self.tools_path.open("a", encoding="utf-8", newline="")
        self.tools_writer = csv.writer(self.tools_f)
        if self.tools_path.stat().st_size == 0:
            self.tools_writer.writerow([
                "call_id", "started_at_iso", "ended_at_iso", "duration_ms",
                "name", "status", "is_error", "input_preview", "result_preview",
            ])

        self.tokens_f = self.tokens_path.open("a", encoding="utf-8", newline="")
        self.tokens_writer = csv.writer(self.tokens_f)
        if self.tokens_path.stat().st_size == 0:
            self.tokens_writer.writerow([
                "timestamp_iso", "turn", "input_tokens", "cache_read_input_tokens",
                "cache_creation_input_tokens", "output_tokens",
                "cumulative_input", "cumulative_output", "cumulative_cost_usd",
            ])

    def write_event(self, event_type: str, payload: dict) -> None:
        rec = {
            "ts_iso": iso_now(),
            "ts_ms": epoch_ms(),
            "type": event_type,
            "payload": payload,
        }
        self.events_f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        self.events_f.flush()

    def write_tool(self, tool: ToolCall) -> None:
        self.tools_writer.writerow([
            tool.call_id,
            tool.started_at_iso,
            tool.ended_at_iso or "",
            tool.duration_ms if tool.duration_ms is not None else "",
            tool.name,
            tool.status,
            "1" if tool.is_error else "0",
            tool.input_preview,
            tool.result_preview or "",
        ])
        self.tools_f.flush()

    def write_agent(self, agent: AgentLifecycle) -> None:
        self.agents_f.write(json.dumps(asdict(agent), ensure_ascii=False, default=str) + "\n")
        self.agents_f.flush()

    def write_tokens(
        self,
        turn: int,
        input_tokens: int,
        cache_read: int,
        cache_creation: int,
        output_tokens: int,
        cumulative_input: int,
        cumulative_output: int,
        cumulative_cost: float,
    ) -> None:
        self.tokens_writer.writerow([
            iso_now(), turn, input_tokens, cache_read, cache_creation,
            output_tokens, cumulative_input, cumulative_output,
            f"{cumulative_cost:.6f}",
        ])
        self.tokens_f.flush()

    def write_error(self, msg: str, raw: Optional[str] = None) -> None:
        line = f"[{iso_now()}] {msg}"
        if raw:
            line += f" :: raw={truncate(raw, 500)}"
        self.errors_f.write(line + "\n")
        self.errors_f.flush()

    def write_summary(self, state: RunState) -> None:
        ended_ms = epoch_ms()
        duration_ms = ended_ms - state.started_at_ms
        summary = {
            "run_id": state.run_id,
            "started_at_iso": state.started_at_iso,
            "ended_at_iso": iso_now(),
            "duration_ms": duration_ms,
            "duration_human": f"{duration_ms / 1000:.1f}s",
            "session_id": state.session_id,
            "model": state.model,
            "cwd": state.cwd,
            "permission_mode": state.permission_mode,
            "turn_count": state.turn_count,
            "max_turns": state.max_turns,
            "line_count": state.line_count,
            "parse_error_count": state.parse_error_count,
            "tool_call_total": sum(state.tool_counts.values()),
            "tool_calls_by_name": dict(state.tool_counts.most_common()),
            "agent_count": len(state.agents),
            "agents": [asdict(a) for a in state.agents.values()],
            "cumulative_input_tokens": state.cumulative_input_tokens,
            "cumulative_output_tokens": state.cumulative_output_tokens,
            "cumulative_cache_read_tokens": state.cumulative_cache_read_tokens,
            "cumulative_cache_creation_tokens": state.cumulative_cache_creation_tokens,
            "cumulative_cost_usd": round(state.cumulative_cost_usd, 6),
            "error_count": state.error_count,
            "errors_recent": list(state.errors),
            "log_paths": {
                "events": str(self.events_path),
                "tools": str(self.tools_path),
                "agents": str(self.agents_path),
                "tokens": str(self.tokens_path),
                "errors": str(self.errors_path),
                "summary": str(self.summary_path),
            },
        }
        self.summary_path.write_text(
            json.dumps(summary, indent=2, ensure_ascii=False, default=str),
            encoding="utf-8",
        )

    def close(self) -> None:
        for f in (self.events_f, self.agents_f, self.errors_f, self.tools_f, self.tokens_f):
            try:
                f.close()
            except Exception:
                pass


# ============================================================
# event handler
# ============================================================

class StreamProcessor:
    """Parses each stream-json line and updates state + logs.

    Stream-json event shapes (claude -p --output-format stream-json):

    - {type: "system", subtype: "init", session_id, model, cwd, permissionMode, ...}
    - {type: "user", message: {...}}
    - {type: "assistant", message: {role, content: [{type: "text"|"tool_use"|"thinking", ...}], usage}}
    - {type: "user", message: {role: "user", content: [{type: "tool_result", tool_use_id, content, is_error}]}}
    - {type: "result", subtype: "success"|"error_max_turns"|..., total_cost_usd, usage, ...}
    - {type: "stream_event", event: {type: "message_start"|"content_block_delta"|...}}  (with --include-partial-messages)

    Heuristics for unknown shapes: still log to events.jsonl, increment line_count,
    don't error out.
    """

    def __init__(self, state: RunState, writers: LogWriters):
        self.state = state
        self.writers = writers

    # --- entry point ---

    def process_line(self, line: str) -> None:
        line = line.rstrip("\r\n")
        if not line:
            return
        self.state.line_count += 1

        try:
            obj = json.loads(line)
        except json.JSONDecodeError as e:
            self.state.parse_error_count += 1
            self.writers.write_event("parse_error", {"raw": truncate(line, 500), "err": str(e)})
            self.writers.write_error(f"parse_error: {e}", raw=line)
            return

        if not isinstance(obj, dict):
            self.writers.write_event("non_dict", {"raw": truncate(line, 500)})
            return

        evtype = obj.get("type")
        try:
            if evtype == "system":
                self._handle_system(obj)
            elif evtype == "user":
                self._handle_user(obj)
            elif evtype == "assistant":
                self._handle_assistant(obj)
            elif evtype == "result":
                self._handle_result(obj)
            elif evtype == "stream_event":
                self._handle_stream_event(obj)
            else:
                self.writers.write_event(f"unknown:{evtype}", obj)
        except Exception as e:
            self.state.error_count += 1
            self.state.errors.append(f"handler_error: {evtype}: {e}")
            self.writers.write_error(f"handler_error type={evtype} err={e}", raw=line)

        # Always write the raw event to the events log for full audit trail
        self.writers.write_event(f"raw:{evtype or 'none'}", {"obj": obj})

    # --- per-type handlers ---

    def _handle_system(self, obj: dict) -> None:
        sub = obj.get("subtype")
        if sub == "init":
            sid = obj.get("session_id")
            if sid:
                self.state.session_id = sid
            self.state.model = obj.get("model") or self.state.model
            self.state.cwd = obj.get("cwd") or self.state.cwd
            self.state.permission_mode = obj.get("permissionMode") or self.state.permission_mode

    def _handle_user(self, obj: dict) -> None:
        msg = obj.get("message") or {}
        content = msg.get("content")
        if isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                btype = block.get("type")
                if btype == "tool_result":
                    self._handle_tool_result(block)

    def _handle_assistant(self, obj: dict) -> None:
        # Each assistant turn message increments turn_count.
        self.state.turn_count += 1
        msg = obj.get("message") or {}
        usage = msg.get("usage") or {}
        if usage:
            input_tokens = int(usage.get("input_tokens") or 0)
            output_tokens = int(usage.get("output_tokens") or 0)
            cache_read = int(usage.get("cache_read_input_tokens") or 0)
            cache_creation = int(usage.get("cache_creation_input_tokens") or 0)

            self.state.cumulative_input_tokens += input_tokens
            self.state.cumulative_output_tokens += output_tokens
            self.state.cumulative_cache_read_tokens += cache_read
            self.state.cumulative_cache_creation_tokens += cache_creation

            # Record per-turn usage row
            self.writers.write_tokens(
                turn=self.state.turn_count,
                input_tokens=input_tokens,
                cache_read=cache_read,
                cache_creation=cache_creation,
                output_tokens=output_tokens,
                cumulative_input=self.state.cumulative_input_tokens,
                cumulative_output=self.state.cumulative_output_tokens,
                cumulative_cost=self.state.cumulative_cost_usd,
            )

        content = msg.get("content")
        if isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                btype = block.get("type")
                if btype == "tool_use":
                    self._handle_tool_use(block)
                elif btype == "text":
                    text = block.get("text") or ""
                    if text.strip():
                        self.state.last_assistant_text.append(truncate(text, 300))
                elif btype == "thinking":
                    pass  # don't log thinking content (privacy / volume)

    def _handle_tool_use(self, block: dict) -> None:
        call_id = block.get("id") or f"call-{epoch_ms()}"
        name = block.get("name") or "<unknown>"
        inp = block.get("input")
        try:
            inp_str = json.dumps(inp, ensure_ascii=False, default=str) if inp else ""
        except Exception:
            inp_str = repr(inp)

        tc = ToolCall(
            call_id=call_id,
            name=name,
            started_at_ms=epoch_ms(),
            started_at_iso=iso_now(),
            input_preview=truncate(inp_str, 300),
        )
        self.state.tool_calls[call_id] = tc
        self.state.tool_counts[name] += 1
        self.state.tool_recent.append(tc)

        # Detect agent spawns
        if name in ("Agent", "Task"):
            self._handle_agent_spawn(block, call_id)

    def _handle_tool_result(self, block: dict) -> None:
        tool_use_id = block.get("tool_use_id")
        if not tool_use_id:
            return
        tc = self.state.tool_calls.get(tool_use_id)

        is_error = bool(block.get("is_error"))
        # tool_result content can be a string, list of blocks, or dict
        result_content = block.get("content")
        if isinstance(result_content, list):
            parts = []
            for blk in result_content:
                if isinstance(blk, dict):
                    parts.append(blk.get("text") or json.dumps(blk, ensure_ascii=False, default=str))
                else:
                    parts.append(str(blk))
            result_str = "\n".join(parts)
        elif isinstance(result_content, str):
            result_str = result_content
        else:
            try:
                result_str = json.dumps(result_content, ensure_ascii=False, default=str)
            except Exception:
                result_str = repr(result_content)

        if tc is not None:
            tc.ended_at_ms = epoch_ms()
            tc.ended_at_iso = iso_now()
            tc.duration_ms = (tc.ended_at_ms - tc.started_at_ms) if tc.started_at_ms else None
            tc.result_preview = truncate(result_str, 400)
            tc.is_error = is_error
            tc.status = "error" if is_error else "ok"
            self.writers.write_tool(tc)
            if is_error:
                self.state.error_count += 1
                self.state.errors.append(f"tool_error:{tc.name}: {truncate(result_str, 200)}")
                self.writers.write_error(
                    f"tool_error tool={tc.name} call_id={tool_use_id}",
                    raw=result_str,
                )
            # Mark agent lifecycle if applicable
            self._handle_agent_result(tool_use_id, result_str, is_error)
        else:
            # Tool result without a known tool_use — log it
            self.writers.write_event("orphan_tool_result", {
                "tool_use_id": tool_use_id,
                "is_error": is_error,
                "result_preview": truncate(result_str, 200),
            })

    def _handle_agent_spawn(self, tool_use_block: dict, call_id: str) -> None:
        inp = tool_use_block.get("input") or {}
        agent = AgentLifecycle(
            agent_id=call_id,
            name=inp.get("subagent_type") or "general-purpose",
            subagent_type=inp.get("subagent_type"),
            description=inp.get("description"),
            started_at_ms=epoch_ms(),
            started_at_iso=iso_now(),
        )
        self.state.agents[call_id] = agent
        self.state.agent_recent.append(agent)
        self.writers.write_agent(agent)

    def _handle_agent_result(self, call_id: str, result_str: str, is_error: bool) -> None:
        agent = self.state.agents.get(call_id)
        if agent is None:
            return
        agent.ended_at_ms = epoch_ms()
        agent.ended_at_iso = iso_now()
        agent.duration_ms = (agent.ended_at_ms - agent.started_at_ms) if agent.started_at_ms else None
        agent.status = "error" if is_error else "completed"
        agent.result_preview = truncate(result_str, 400)
        self.writers.write_agent(agent)

    def _handle_result(self, obj: dict) -> None:
        # Final result event with cost + usage
        cost = obj.get("total_cost_usd")
        if cost is not None:
            try:
                self.state.cumulative_cost_usd = float(cost)
            except (TypeError, ValueError):
                pass
        sub = obj.get("subtype")
        if sub and sub != "success":
            self.state.error_count += 1
            self.state.errors.append(f"result:{sub}: {truncate(json.dumps(obj, default=str), 200)}")
            self.writers.write_error(f"result_subtype={sub}", raw=json.dumps(obj, default=str))

    def _handle_stream_event(self, obj: dict) -> None:
        # Partial message deltas — kept in events.jsonl only, not surfaced to TUI to avoid noise.
        pass


# ============================================================
# TUI renderer
# ============================================================

def render_layout(state: RunState) -> Group:
    if not HAS_RICH:
        return None  # type: ignore

    # --- Header / status ---
    elapsed_s = (epoch_ms() - state.started_at_ms) / 1000
    header = Table.grid(expand=True)
    header.add_column(ratio=1)
    header.add_column(ratio=1, justify="right")
    left = Text()
    left.append("run-id: ", style="dim")
    left.append(state.run_id, style="bold")
    left.append("    session: ", style="dim")
    left.append(state.session_id or "(awaiting init)", style="cyan")
    right = Text()
    right.append("model: ", style="dim")
    right.append(state.model or "?", style="bold")
    right.append("    elapsed: ", style="dim")
    right.append(f"{elapsed_s:.1f}s", style="bold")
    header.add_row(left, right)

    # --- Progress bar (turns) ---
    progress = Progress(
        TextColumn("[bold]turn[/]"),
        BarColumn(bar_width=None),
        TextColumn("{task.completed}/{task.total}"),
        TextColumn("•"),
        TextColumn("tool_calls={task.fields[tools]}"),
        TextColumn("•"),
        TextColumn("errors={task.fields[errors]}"),
        expand=True,
    )
    progress.add_task(
        "turn",
        total=state.max_turns,
        completed=state.turn_count,
        tools=sum(state.tool_counts.values()),
        errors=state.error_count,
    )

    # --- Tool counts ---
    tool_table = Table(title="tool counts (top 12)", expand=True, show_lines=False)
    tool_table.add_column("name", style="cyan")
    tool_table.add_column("n", justify="right", style="bold")
    for name, n in state.tool_counts.most_common(12):
        tool_table.add_row(name, str(n))
    if not state.tool_counts:
        tool_table.add_row("(no tool calls yet)", "0")

    # --- Recent tools ---
    recent_tool_table = Table(title="recent tool calls (latest 8)", expand=True)
    recent_tool_table.add_column("status", width=8)
    recent_tool_table.add_column("name", style="cyan")
    recent_tool_table.add_column("ms", justify="right")
    recent_tool_table.add_column("input/result", overflow="ellipsis", no_wrap=True)
    for tc in list(state.tool_recent)[-8:]:
        status_style = "green" if tc.status == "ok" else ("red" if tc.status == "error" else "yellow")
        prev = tc.result_preview if tc.result_preview else f"→ {tc.input_preview}"
        recent_tool_table.add_row(
            Text(tc.status, style=status_style),
            tc.name,
            str(tc.duration_ms) if tc.duration_ms is not None else "—",
            truncate(prev, 80),
        )

    # --- Agents ---
    agent_table = Table(title=f"subagents ({len(state.agents)})", expand=True)
    agent_table.add_column("status", width=10)
    agent_table.add_column("type", style="cyan")
    agent_table.add_column("description", overflow="ellipsis", no_wrap=True)
    agent_table.add_column("ms", justify="right")
    for a in list(state.agent_recent)[-6:]:
        st_style = {"running": "yellow", "completed": "green", "error": "red"}.get(a.status, "white")
        agent_table.add_row(
            Text(a.status, style=st_style),
            a.subagent_type or a.name or "?",
            a.description or "",
            str(a.duration_ms) if a.duration_ms is not None else "—",
        )
    if not state.agents:
        agent_table.add_row("—", "(no subagents spawned yet)", "", "")

    # --- Tokens ---
    tok_table = Table(title="token usage (cumulative)", expand=True)
    tok_table.add_column("metric", style="dim")
    tok_table.add_column("value", justify="right", style="bold")
    tok_table.add_row("input", f"{state.cumulative_input_tokens:,}")
    tok_table.add_row("output", f"{state.cumulative_output_tokens:,}")
    tok_table.add_row("cache_read", f"{state.cumulative_cache_read_tokens:,}")
    tok_table.add_row("cache_creation", f"{state.cumulative_cache_creation_tokens:,}")
    tok_table.add_row("cost (USD)", f"${state.cumulative_cost_usd:.4f}")

    # --- Errors ---
    err_table = Table(title=f"errors ({state.error_count})", expand=True)
    err_table.add_column("recent", overflow="ellipsis", no_wrap=True)
    for e in list(state.errors)[-6:]:
        err_table.add_row(Text(truncate(str(e), 120), style="red"))
    if not state.errors:
        err_table.add_row(Text("(no errors)", style="green"))

    # --- Recent assistant text ---
    text_panel_body = Text("\n".join(state.last_assistant_text) or "(no assistant text yet)", overflow="fold")
    text_panel = Panel(text_panel_body, title="last assistant text (5)", expand=True)

    # Compose
    top = Panel(Group(header, progress), title="claude_viz", expand=True)

    grid = Table.grid(expand=True)
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)
    grid.add_row(tool_table, recent_tool_table)
    grid.add_row(agent_table, tok_table)
    grid.add_row(err_table, text_panel)

    return Group(top, grid)


# ============================================================
# main
# ============================================================

def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Extreme-logging visualizer for claude stream-json.")
    p.add_argument("--max-turns", type=int, default=250, help="Display only — actual cap enforced by claude CLI.")
    p.add_argument("--log-dir", type=str, required=True, help="Directory for log files.")
    p.add_argument("--run-id", type=str, required=True, help="Run identifier (used as filename prefix).")
    p.add_argument("--no-tui", action="store_true", help="Disable TUI; logs only.")
    p.add_argument("--refresh-hz", type=float, default=4.0, help="TUI refresh frequency (default: 4 Hz).")
    return p.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)

    log_dir = Path(args.log_dir).expanduser().resolve()
    run_id = args.run_id
    use_tui = (not args.no_tui) and HAS_RICH and sys.stdout.isatty()

    state = RunState(run_id=run_id, log_dir=log_dir, max_turns=args.max_turns)
    writers = LogWriters(log_dir=log_dir, run_id=run_id)
    proc = StreamProcessor(state, writers)

    # graceful shutdown — write summary on any signal
    def _shutdown(signum: int, frame: Any) -> None:
        writers.write_summary(state)
        writers.close()
        sys.exit(128 + signum)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, _shutdown)

    writers.write_event("viz_start", {
        "run_id": run_id,
        "log_dir": str(log_dir),
        "max_turns": args.max_turns,
        "use_tui": use_tui,
        "has_rich": HAS_RICH,
        "started_at_iso": state.started_at_iso,
        "pid": os.getpid(),
    })

    try:
        if use_tui:
            console = Console()
            with Live(
                render_layout(state),
                console=console,
                refresh_per_second=args.refresh_hz,
                screen=False,  # don't take over terminal — preserve scrollback
                vertical_overflow="visible",
            ) as live:
                for line in sys.stdin:
                    proc.process_line(line)
                    live.update(render_layout(state))
        else:
            # Quiet mode — just process and emit periodic stats to stderr
            last_emit = 0.0
            for line in sys.stdin:
                proc.process_line(line)
                now = time.time()
                if now - last_emit > 5.0:
                    last_emit = now
                    sys.stderr.write(
                        f"[viz] line={state.line_count} turn={state.turn_count} "
                        f"tools={sum(state.tool_counts.values())} agents={len(state.agents)} "
                        f"errors={state.error_count}\n"
                    )
                    sys.stderr.flush()
    except BrokenPipeError:
        # claude exited; finish gracefully
        pass
    except KeyboardInterrupt:
        pass
    finally:
        writers.write_event("viz_end", {
            "ended_at_iso": iso_now(),
            "line_count": state.line_count,
            "turn_count": state.turn_count,
            "error_count": state.error_count,
        })
        writers.write_summary(state)
        writers.close()

    # Final stderr summary so a non-tty caller sees totals
    sys.stderr.write(
        f"\n[viz] DONE run_id={run_id} turns={state.turn_count}/{state.max_turns} "
        f"tools={sum(state.tool_counts.values())} agents={len(state.agents)} "
        f"errors={state.error_count} cost=${state.cumulative_cost_usd:.4f}\n"
        f"[viz] summary: {writers.summary_path}\n"
    )
    sys.stderr.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
