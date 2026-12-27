#!/usr/bin/env python3
"""Write what Claude says and does to one log, so Stephen can watch it in a second terminal.

Claude Code runs this for each message, tool call and result. Watch it with:
tail -F ~/.claude/logs/live.log
It never blocks Claude: any problem here is ignored, and it prints nothing.
"""
import json
import os
import sys
import time
from pathlib import Path

MAX_BYTES = 5_000_000  # then the log moves to live.log.1, replacing the last one


def as_text(value):
    return value if isinstance(value, str) else json.dumps(value, indent=2, ensure_ascii=False)


def entry(event):
    """Return the log text for one hook event, or an empty string to log nothing."""
    kind = event["hook_event_name"]
    if kind == "MessageDisplay":
        return event.get("delta", "").strip()
    tool = event["tool_name"]
    if kind == "PreToolUse":
        given = event["tool_input"]
        if tool == "Bash":
            return f"$ {given['command']}"
        return f"{tool} {as_text(given)}"
    if kind == "PostToolUseFailure":
        return f"FAILED {tool}\n{as_text(event.get('error', ''))}"
    result = event.get("tool_response", "")
    if tool == "Bash" and isinstance(result, dict):
        result = "\n".join(filter(None, (result.get("stdout"), result.get("stderr"))))
    return f"done {tool}\n{as_text(result)}"


def main():
    event = json.load(sys.stdin)
    text = entry(event)
    if not text:
        return
    who = f"{Path(event.get('cwd', '')).name} {event.get('session_id', '')[:4]}"
    if event.get("agent_type"):
        who += f" {event['agent_type']} {event.get('agent_id', '')[:4]}"
    folder = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "logs"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    log = folder / "live.log"
    if log.exists() and log.stat().st_size > MAX_BYTES:
        log.replace(folder / "live.log.1")
    # Only Stephen can read it, because output can contain private data.
    with open(os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600), "a", encoding="utf-8") as out:
        out.write(f"\n[{time.strftime('%H:%M:%S')} {who}]\n{text.rstrip()}\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
