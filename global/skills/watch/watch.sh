#!/usr/bin/env bash
# Open one screen with four live windows on Claude's work. Safe to repeat.
#   watch.sh          show it in this terminal
#   watch.sh --open   show it in a new Windows Terminal window, from WSL
set -euo pipefail
logs=${CLAUDE_CONFIG_DIR:-$HOME/.claude}/logs
session=claude-watch

command -v tmux >/dev/null || { echo "FAIL tmux is not installed. Run: sudo apt install -y tmux" >&2; exit 1; }
if [[ ${1:-} == --open ]]; then
  command -v wt.exe >/dev/null || { echo "FAIL Windows Terminal was not found. Run this in a second terminal: $0" >&2; exit 1; }
  wt.exe -w new wsl.exe -d "$WSL_DISTRO_NAME" -- bash "$(readlink -f "$0")" >/dev/null 2>&1 &
  echo "ok   opened the dashboard in a new window"
  exit 0
fi

if ! tmux has-session -t "=$session" 2>/dev/null; then
  mkdir -p -m 700 "$logs"
  pane() { printf 'exec tail -n 200 -F %q 2>/dev/null' "$logs/$1.log"; }
  # Steps and reasoning top left, tests below it, commands and output right, metrics along the bottom.
  steps=$(tmux new-session -d -s "$session" -x 200 -y 50 -P -F '#{pane_id}' "$(pane steps)")
  metrics=$(tmux split-window -v -l 15% -t "$steps" -P -F '#{pane_id}' "$(pane metrics)")
  live=$(tmux split-window -h -l 55% -t "$steps" -P -F '#{pane_id}' "$(pane live)")
  tests=$(tmux split-window -v -l 40% -t "$steps" -P -F '#{pane_id}' "$(pane tests)")
  tmux select-pane -t "$steps" -T "Steps, reasoning, context"
  tmux select-pane -t "$live" -T "Commands and output"
  tmux select-pane -t "$tests" -T "Tests"
  tmux select-pane -t "$metrics" -T "Tokens, cost, speed"
  tmux set-option -t "$session" mouse on >/dev/null
  tmux set-option -w -t "$session" pane-border-status top
  tmux set-option -w -t "$session" pane-border-format ' #{pane_title} '
fi
[[ -t 1 ]] || { echo "ok   the dashboard is ready. Show it with: tmux attach -t $session"; exit 0; }
exec tmux attach -t "=$session"
