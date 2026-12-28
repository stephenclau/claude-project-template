---
name: watch
description: Open Stephen's live dashboard of what Claude is doing, with windows for steps and reasoning, commands and output, tests, and tokens and cost. Use when he asks to watch, see or monitor the work, or to open the dashboard, console or logs.
---

# Open the dashboard

1. Run `"${CLAUDE_SKILL_DIR}/watch.sh" --open`. It opens a new Windows Terminal window with four live panes.
2. If it prints `FAIL`, tell Stephen the one thing it says is missing.
3. Say what each pane shows: steps, reasoning and loaded rule files; every command with its full output; tests as they run; tokens, context, cost and speed.

The logs are in `~/.claude/logs`. They can hold anything a command printed, so never copy them into a repo, PR or message.
Cloud sessions don't write to them. Point Stephen to claude.ai/code for those.
