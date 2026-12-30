# Project: CHANGE ME

Stephen's global rules load separately and always apply. This file holds only what is specific to this repo.

## This project

- **End result:** what exists when this is done, and who it is for
- **Stack:** only if it differs from the defaults
- **Out of scope:**

## Skills: look them up, don't guess

Fixed rule, the same in every project. Follow it once the plan is agreed, and again when the plan gains a new kind of work.

1. **List the work.** Read the agreed plan and list the kinds of work Claude will do here.
2. **Name the need.** For each one, decide whether it needs a skill at all. If it does, write what the skill must cover, and the words in the plan that show it, under "Skills needed" in `docs/plan.md`. Finish this before opening any catalog, so what's on offer doesn't steer it. Needing none is a good answer.
3. **Look for a match.** For each need, stop at the first one that fits:
   1. **skill-shelf:** run `/skill-shelf:pick docs/plan.md`. If that command is missing, clone `https://github.com/stephenclau/skill-shelf` into a temporary folder and follow its `skills/pick/SKILL.md`. If the clone is refused, read the same files from `https://raw.githubusercontent.com/stephenclau/skill-shelf/main/`, starting with `shelf/index.md`.
   2. **Claude plugin directory:** search it with `SearchPlugins`, loading that tool first if it's deferred. If it's missing, filter the output of `claude plugin list --available --json`. Search for the kind of work, never the plan's text or anyone's name. Use a match that's already on. Otherwise show Stephen what it adds and who made it, and let him turn it on. It may not load until a new thread or session, so carry on with other work. If neither search works, say so and go to the next step.
   3. **Other public skill repos:** read every file and check the licence first. Show Stephen what it does and where it's from, and install it only after a yes.
   4. **No match anywhere:** say so, use your own judgment and move forward.

How the picker chooses lives in skill-shelf. Change it there, not here.

## How this repo works

- Requirements live in `docs/requirements.md`. Tag each test with the ID it proves.
- Read `docs/what-didnt-work.md` before planning. When an approach is dropped or Stephen corrects you, add a row there in the same piece of work. On a public repo this file is published, so leave out real names, secrets and client details.
- If a lesson there is true in every project, propose it for the global rules or a skill.
- Write the plan in `docs/plan.md` before coding.
- Keep `STATUS.md` current. It feeds the stand-up.
- Check your work with `scripts/check.sh` before opening a PR.
- Start every check with `run` in `scripts/check.sh`, and pipe any other live output through `scripts/pretty.py`. That is the default look. Don't restyle it.
