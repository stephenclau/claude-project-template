#!/usr/bin/env bash
# Install Stephen's global setup for Claude Code on this machine. Safe to run again.
# Adds: his rules, the delete guard, the new-repo skill, and the permission rules.
set -euo pipefail
cd "$(dirname "$0")/.."
target=${CLAUDE_CONFIG_DIR:-$HOME/.claude}

missing=()
for tool in git gh jq python3; do command -v "$tool" >/dev/null || missing+=("$tool"); done
python3 -c 'import ensurepip' 2>/dev/null || missing+=(python3-venv)
if ((${#missing[@]})); then
  echo "Install these first: sudo apt install -y ${missing[*]}"
  exit 1
fi
if ! gh auth status >/dev/null 2>&1; then
  echo "Sign in to GitHub first: gh auth login --hostname github.com --git-protocol https --web"
  exit 1
fi

mkdir -p "$target/hooks" "$target/skills/new-repo" "$HOME/projects"
for file in CLAUDE.md settings.json; do
  if [[ -f $target/$file && ! -e $target/$file.backup ]]; then cp "$target/$file" "$target/$file.backup"; fi
done
cp .claude/how-stephen-works.md "$target/CLAUDE.md"
cp .claude/hooks/guard.py "$target/hooks/guard.py"
cp global/skills/new-repo/* "$target/skills/new-repo/"
chmod +x "$target/skills/new-repo/new-repo.sh"

TARGET=$target python3 - <<'PY'
import json
import os
from pathlib import Path

target = Path(os.environ["TARGET"])
path = target / "settings.json"
settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
template = json.loads(Path(".claude/settings.json").read_text(encoding="utf-8"))["permissions"]
template["allow"] = [rule for rule in template["allow"] if "check.sh" not in rule]
template["allow"].append(f"Bash({target}/skills/new-repo/new-repo.sh *)")
permissions = settings.setdefault("permissions", {})
for kind in ("allow", "ask", "deny"):
    rules = permissions.setdefault(kind, [])
    rules += [rule for rule in template[kind] if rule not in rules]
guard = {"type": "command", "command": "python3", "args": [str(target / "hooks/guard.py")]}
hooks = settings.setdefault("hooks", {}).setdefault("PreToolUse", [])
if not any(guard in entry.get("hooks", []) for entry in hooks):
    hooks.append({"matcher": "Bash", "hooks": [guard]})
path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
PY
echo "ok   rules, delete guard, permissions and the new-repo skill are in $target"
echo "ok   new projects go in $HOME/projects"
echo "Start a new Claude session in that folder and say: spin up a new repo for ..."
