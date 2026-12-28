#!/usr/bin/env bash
# Keep the skill picker on this machine current. install.sh and update.sh run this.
# One clone of skill-shelf, linked as a plugin, gives every project /skill-shelf:pick.
# Anything printed here is read by Claude.
set -uo pipefail
target=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
shelf=$HOME/.local/share/skill-shelf
url=${SHELF_URL:-https://github.com/stephenclau/skill-shelf}
export GIT_TERMINAL_PROMPT=0

if [[ ! -d $shelf/.git ]]; then
  mkdir -p "$(dirname "$shelf")"
  if ! timeout 8 git clone --quiet "$url" "$shelf" >/dev/null 2>&1; then
    echo "Could not download the skill picker from GitHub. It will try again next session. Tell Stephen if this keeps happening."
    exit 0
  fi
fi
mkdir -p "$target/skills"
[[ -e $target/skills/skill-shelf ]] || ln -sfn "$shelf" "$target/skills/skill-shelf"

before=$(git -C "$shelf" rev-parse HEAD)
if ! timeout 8 git -C "$shelf" pull --quiet --ff-only >/dev/null 2>&1; then
  echo "Could not update the skill picker from GitHub. Using the last copy. Tell Stephen if this keeps happening."
elif ! git -C "$shelf" diff --quiet "$before" HEAD -- skills/pick; then
  echo "The skill picker just changed. If you use /skill-shelf:pick in this session, read $shelf/skills/pick/SKILL.md first and follow that version."
fi
exit 0
