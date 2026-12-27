#!/usr/bin/env python3
"""Merge the template's permission rules and hooks into a Claude settings folder, and turn on
the views that show what Claude is doing.

Stephen's own settings stay. Rules this script added before are removed when the
template drops them, so the folder always matches the latest template.
"""
import json
import shlex
import sys
from pathlib import Path

target, clone = Path(sys.argv[1]), Path(__file__).resolve().parents[1]
path, record = target / "settings.json", target / ".template-permissions.json"

LOGGED = ("MessageDisplay", "PreToolUse", "PostToolUse", "PostToolUseFailure", "InstructionsLoaded", "Stop", "SubagentStop")


def load(file):
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}


settings, previous = load(path), load(record)
source = load(clone / ".claude/settings.json")["permissions"]
managed = {kind: [r for r in source[kind] if "check.sh" not in r] for kind in ("allow", "ask", "deny")}
managed["allow"] += [f"Bash({base}/skills/new-repo/new-repo.sh *)" for base in (target, clone / "global")]

permissions = settings.setdefault("permissions", {})
added = {}
for kind, rules in managed.items():
    old = previous.get(kind, [])
    mine = [r for r in permissions.get(kind, []) if r not in old]
    added[kind] = [r for r in rules if r not in mine]
    permissions[kind] = mine + added[kind]

for event, matcher, command, file, timeout in (
    ("PreToolUse", "Bash", "python3", target / "hooks/guard.py", 10),
    ("SessionStart", "startup|resume", "bash", clone / "global/update.sh", 20),
    *((event, "", "python3", clone / "global/live_log.py", 5) for event in LOGGED),
):
    entries = settings.setdefault("hooks", {}).setdefault(event, [])
    known = any(str(file) in h.get("args", []) for entry in entries for h in entry.get("hooks", []))
    if not known:
        hook = {"type": "command", "command": command, "args": [str(file)], "timeout": timeout}
        entries.append({"matcher": matcher, "hooks": [hook]})

# Defaults that make the work visible. A value Stephen set himself wins.
settings.setdefault("verbose", True)
settings.setdefault("showThinkingSummaries", True)
settings.setdefault("statusLine", {"type": "command", "command": f"python3 {shlex.quote(str(clone / 'global/live_log.py'))} status"})

path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
record.write_text(json.dumps(added, indent=2) + "\n", encoding="utf-8")
