#!/usr/bin/env python3
"""Write what Claude thinks, says, does and spends to logs Stephen can watch live.

Claude Code runs this as a hook for each message, tool call and result, and as the
status line. Everything goes to ~/.claude/logs, one file per window of the dashboard:

steps.log    each step Claude announces, its reasoning, and the rule files it loaded
live.log     the steps, plus every tool call with its full output and time taken
tests.log    test runs as they happen (written by scripts/check.sh)
metrics.log  tokens, context, cache, cost and speed after each reply

It never blocks Claude: any problem here is ignored, and hooks print nothing.
"""
import fcntl
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pretty  # noqa: E402

MAX_BYTES = 5_000_000  # then the log moves to NAME.1, replacing the last one
FOLDER = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "logs"


def private(path, flags):
    # Only Stephen can read these, because output can contain private data.
    return os.open(path, flags | os.O_CREAT, 0o600)


def append(name, text):
    log = FOLDER / name
    if log.exists() and log.stat().st_size > MAX_BYTES:
        log.replace(FOLDER / f"{name}.1")
    with open(private(log, os.O_WRONLY | os.O_APPEND), "a", encoding="utf-8") as out:
        out.write(text)


def as_text(value):
    return value if isinstance(value, str) else json.dumps(value, indent=2, ensure_ascii=False)


def unseen_thoughts(event):
    """Return the thinking summaries added to the transcript since the last look.

    Claude Code sends no message events for subagents, so for those add their words too.
    """
    path, who, agent = Path(event["transcript_path"]), event["session_id"], event.get("agent_id")
    if agent:
        path, who = path.with_suffix("") / "subagents" / f"agent-{agent}.jsonl", f"{who}-{agent}"
    seen = FOLDER / ".seen"
    seen.mkdir(mode=0o700, exist_ok=True)
    with open(private(seen / who, os.O_RDWR), "r+", encoding="utf-8") as state:
        fcntl.flock(state, fcntl.LOCK_EX)  # parallel tool calls run this at the same time
        start = int(state.read() or 0)
        with open(path, "rb") as transcript:
            transcript.seek(start)
            new = transcript.read()
        new = new[: new.rfind(b"\n") + 1]  # leave a half-written line for next time
        state.seek(0)
        state.write(str(start + len(new)))
    found = []
    for line in new.splitlines():
        record = json.loads(line)
        content = record.get("message", {}).get("content")
        if record.get("type") != "assistant" or not isinstance(content, list):
            continue
        for block in content:
            if block.get("type") == "thinking" and block["thinking"].strip():
                found.append(f"reasoning: {block['thinking'].strip()}")
            elif agent and block.get("type") == "text" and block["text"].strip():
                found.append(block["text"].strip())
    return found


def took(event):
    ms = event.get("duration_ms")
    return "" if ms is None else f" in {ms / 1000:.1f}s"


def call(tool, given):
    """Show a tool call the way it reads in an editor: a command, a file, or a diff."""
    if tool == "Bash":
        return f"$ {given['command']}"
    path = given.get("file_path")
    if tool == "Read" and path:
        return f"Read {path}"
    if tool in ("Edit", "Write") and path:
        lines = [f"- {line}" for line in given.get("old_string", "").splitlines()]
        lines += [f"+ {line}" for line in given.get("new_string", given.get("content", "")).splitlines()]
        return "\n".join([f"{tool} {path}", *lines])
    return f"{tool} {as_text(given)}"


def entry(event):
    """Return (text, is it a step) for one hook event."""
    kind = event["hook_event_name"]
    if kind == "MessageDisplay":
        return event.get("delta", "").strip(), True
    if kind == "InstructionsLoaded":
        return f"context loaded: {event['file_path']}", True
    if kind in ("Stop", "SubagentStop"):  # only here to pick up the last reasoning
        return "", False
    tool = event["tool_name"]
    if kind == "PreToolUse":
        return call(tool, event["tool_input"]), False
    if kind == "PostToolUseFailure":
        return f"FAILED {tool}{took(event)}\n{as_text(event.get('error', ''))}", False
    result = event.get("tool_response", "")
    if tool == "Bash" and isinstance(result, dict):
        result = "\n".join(filter(None, (result.get("stdout"), result.get("stderr"))))
    elif tool == "Read" and isinstance(result, dict) and "content" in result.get("file", {}):
        result = result["file"]["content"]
    elif tool in ("Edit", "Write"):  # the change is already shown above
        result = ""
    return f"done {tool}{took(event)}\n{as_text(result)}", False


def label(event):
    who = f"{Path(event.get('cwd', '')).name} {event.get('session_id', '')[:4]}"
    if event.get("agent_type"):
        who += f" {event['agent_type']} {event.get('agent_id', '')[:4]}"
    return f"[{time.strftime('%H:%M:%S')} {who}]"


def hook(event):
    if event["hook_event_name"] == "PreToolUse":
        time.sleep(0.1)  # the step it belongs to arrives at the same moment, and goes first
    try:
        parts = [(text, True) for text in unseen_thoughts(event)]
    except (OSError, ValueError, KeyError):
        parts = []
    for text, step in [*parts, entry(event)]:
        if text:
            block = f"\n{label(event)}\n{text.rstrip()}\n"
            append("live.log", block)
            if step:
                append("steps.log", block)


def short(count):
    if count >= 1_000_000:
        return f"{count / 1_000_000:g}M"
    return f"{count / 1000:.1f}k" if count >= 1000 else str(count)


def status(event):
    """Return the status line: context, tokens, cache, cost, speed and plan limits."""
    window, cost = event.get("context_window") or {}, event.get("cost") or {}
    usage = window.get("current_usage") or {}
    parts = [event.get("model", {}).get("display_name", "")]
    if window.get("used_percentage") is not None:
        parts.append(f"context {window['used_percentage']}% of {short(window.get('context_window_size', 0))}")
    if usage:
        read, wrote = usage.get("cache_read_input_tokens", 0), usage.get("cache_creation_input_tokens", 0)
        parts.append(
            f"last call {short(usage.get('input_tokens', 0) + read + wrote)} in "
            f"({short(read)} cached), {short(usage.get('output_tokens', 0))} out"
        )
    ratio = (event.get("prompt_cache") or {}).get("hit_ratio")
    if ratio is not None:
        parts.append(f"cache hits {ratio:.0%}")
    if cost:
        parts.append(f"${cost.get('total_cost_usd', 0):.2f} est.")
        parts.append(f"{cost.get('total_api_duration_ms', 0) / 1000:.0f}s model time")
    for key, name in (("five_hour", "5h limit"), ("seven_day", "7d limit")):
        used = ((event.get("rate_limits") or {}).get(key) or {}).get("used_percentage")
        if used is not None:
            parts.append(f"{name} {used:.0f}%")
    return " | ".join(filter(None, parts))


def main():
    event = json.load(sys.stdin)
    if "status" in sys.argv[1:]:
        line = status(event)
        print(pretty.metrics(line))
    FOLDER.mkdir(mode=0o700, parents=True, exist_ok=True)
    if "status" not in sys.argv[1:]:
        hook(event)
    elif event.get("context_window", {}).get("current_usage"):
        last = FOLDER / ".seen" / f"{event['session_id']}.status"
        last.parent.mkdir(mode=0o700, exist_ok=True)
        if not last.exists() or last.read_text(encoding="utf-8") != line:
            last.write_text(line, encoding="utf-8")
            append("metrics.log", f"{label(event)} {line}\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
