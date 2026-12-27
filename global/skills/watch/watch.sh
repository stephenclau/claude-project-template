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

pretty=$(cd "$(dirname "$(readlink -f "$0")")/../../.." && pwd)/scripts/pretty.py
tmux() { command tmux -L "$session" "$@"; }  # its own server, so his other tmux windows keep their look
if ! tmux has-session -t "=$session" 2>/dev/null; then
  mkdir -p -m 700 "$logs"
  # Start every pane with this, so new ones get the same look.
  pane() { printf 'tail -n 200 -F %q 2>/dev/null | python3 %q' "$logs/$1.log" "$pretty"; }
  rows=50 columns=200
  if [[ -t 1 ]]; then rows=$(tput lines) columns=$(tput cols); fi
  # Steps and reasoning top left, tests below it, commands and output right, metrics along the bottom.
  steps=$(tmux -f /dev/null new-session -d -s "$session" -x "$columns" -y "$rows" -P -F '#{pane_id}' "$(pane steps)")
  metrics=$(tmux split-window -v -l 15% -t "$steps" -P -F '#{pane_id}' "$(pane metrics)")
  live=$(tmux split-window -h -l 55% -t "$steps" -P -F '#{pane_id}' "$(pane live)")
  tests=$(tmux split-window -v -l 40% -t "$steps" -P -F '#{pane_id}' "$(pane tests)")
  tmux select-pane -t "$metrics" -T "TOKENS, COST, SPEED"
  tmux select-pane -t "$tests" -T "TESTS"
  tmux select-pane -t "$live" -T "COMMANDS AND OUTPUT"
  tmux select-pane -t "$steps" -T "STEPS, REASONING, CONTEXT"
  tmux select-pane -t "$steps"
  # VS Code Dark+: editor background, tab-like titles, blue status bar.
  tmux set-option -g default-terminal tmux-256color
  tmux set-option -as terminal-features ',*:RGB'
  tmux set-option -g mouse on
  tmux set-option -g window-style 'bg=#1e1e1e,fg=#d4d4d4'
  tmux set-option -g pane-border-style 'fg=#444444,bg=#1e1e1e'
  tmux set-option -g pane-active-border-style 'fg=#007acc,bg=#1e1e1e'
  tmux set-option -g pane-border-status top
  tmux set-option -g pane-border-format '#{?pane_active,#[fg=#ffffff],#[fg=#969696]}#[bg=#2d2d2d] #{pane_title} '
  tmux set-option -g status-style 'bg=#007acc,fg=#ffffff'
  tmux set-option -g status-left ' Claude, live '
  tmux set-option -g status-left-length 20
  tmux set-option -g window-status-current-format ''
  tmux set-option -g status-right ' %H:%M '
fi
[[ -t 1 ]] || { echo "ok   the dashboard is ready. Show it with: tmux -L $session attach"; exit 0; }
command tmux -L "$session" attach -t "=$session"
