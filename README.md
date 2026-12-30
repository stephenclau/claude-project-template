# Claude Project Template

Stephen Lau's personal template for Claude Code projects. Not affiliated with Anthropic.

Every new code project starts here, with the rules, tests, scans and releases already wired.

## 🚀 Start a project

**One time per machine,** in WSL or Linux:

```bash
cd ~/claude-project-template && git switch main && git pull && global/install.sh
```

**Then just ask.** Start a Claude Code session in `~/projects` and say "spin up a new repo for X". Claude creates the repo from this template, protects it, and asks what you want the end result to be.

**Your rules stay current by themselves.** The install links your home folder to one clone of this repo, which updates whenever a Claude session starts. Cloud sessions fetch the latest rules from GitHub.

| When you change | Who gets it | When |
|---|---|---|
| Rules, delete guard, dashboard, permissions, skills | Every project on the machine | Next session after you merge |
| Rules, the order to look for skills in, new-repo steps | Cloud sessions, in every project | Next session after you merge |
| Workflows, scripts, GitHub settings | New projects only | When they are created |
| Skill picker, or what's on the shelf | Every project on the machine | Next session after you merge in skill-shelf |
| The order to look for skills in, the "what didn't work" file | New projects only | When they are created |

Without Claude: `~/.claude/skills/new-repo/new-repo.sh my-app --public "What it does"`

## 👀 Watch Claude work

Say "open the dashboard". A new window opens with four live panes, covering every Claude Code session on the machine. Each entry names its project, session and agent.

| Pane | Shows | File in `~/.claude/logs` |
|---|---|---|
| Steps | Each step Claude announces, summaries of its reasoning, the rule files it loaded | `steps.log` |
| Commands | The steps, plus every tool call with its full output and time taken | `live.log` |
| Tests | Test runs line by line, as they happen | `tests.log` |
| Tokens | Context used, tokens in and out, cache hits, estimated cost, model time | `metrics.log` |

This look is the default for every project made from this template. `scripts/pretty.py` holds it, and each new project gets a copy, so test runs look the same in the terminal, in CI and in the dashboard. To add a check, start it with `run` in `scripts/check.sh`.

The colors follow the VS Code Dark+ theme: commands, code, JSON, diffs and test results are highlighted, reasoning is in comment green, and failures are red. The log files stay plain text.

The panes are one `tmux` session. To put one on its own in another window, run `tail -F` on its file and pipe it into `scripts/pretty.py`. Claude's own window also shows full tool output, reasoning summaries and a status line with the token numbers. To turn those off, set `verbose` or `showThinkingSummaries` to `false`, or set your own `statusLine`, in `~/.claude/settings.json`.

- Claude Code gives summaries of its reasoning, not the raw text. They can appear just after the step they belong to.
- A command's output appears when it finishes. Tests run through `scripts/check.sh` stream live.
- The token numbers come from the session on screen. Its subagents and background sessions don't get their own line.
- Cloud sessions don't write here. Open those at [claude.ai/code](https://claude.ai/code).
- The logs can contain anything a command prints, so only your user can read them. They stay on the machine. Past 5 MB a log starts over and keeps one older copy.

## 🏗️ Pipeline

`00-pipeline.yml` runs the steps below. Nothing ships unless every check passes, and the image that ships is the one that was scanned.

| Step | Stage | What it does |
|---|---|---|
| 01 | Every PR | Check the title, stop mass deletions |
| 02 | Source checks, in parallel | Tests, traceability, coverage to Codacy |
| 03 | | Secrets in the full git history (gitleaks) |
| 04 | | Static analysis (CodeQL, public repos) |
| 05 | | Dependency CVEs (Google OSV) |
| 06 | | OWASP Top 10 rules (Semgrep) |
| 07 | Build | Build one image, scan it with Trivy, write CycloneDX and SPDX SBOMs |
| 08 | Release | Open the release PR, tag it once you merge |
| 09 | Ship | Push the scanned image to GHCR and Docker Hub, attach the SBOMs |
| 10 | Docs | Publish the README, `docs/` and changelog to GitHub Pages (public repos) |

Images build when there is a `Dockerfile` in the root. Without one, the scans still run and the SBOMs cover the source. To add a step, create the next numbered file and call it from `00-pipeline.yml`.

## 🧩 Skills for a project

Every new project's `CLAUDE.md` carries the same fixed rule: name what the plan needs first, then look in [skill-shelf](https://github.com/stephenclau/skill-shelf), then in the Claude plugin directory, then in other public skill repos. Only if none has a match does Claude work it out itself.

So a plugin you uninstall isn't lost. When a plan needs it, Claude finds it again and asks you to turn it back on.

The rule is here and the picker is in skill-shelf, so changing how it picks never means changing this template. On your machine, the global install adds `/skill-shelf:pick` and updates it at every session start.

Cloud sessions don't get anything from your machine. The skill-shelf plugin brings them these rules, the skill rule and the picker, so a new Claude project needs neither repo added to it. Add skill-shelf once to your Claude account: [Customize > Plugins](https://claude.ai/customize/plugins), **Add**, **Add marketplace**, `stephenclau/skill-shelf`, add the plugin, then turn on **Sync automatically**.

## 🧠 What didn't work

Each new project has `docs/what-didnt-work.md`: what was tried, what went wrong, and what to do instead. Claude reads it before planning and adds to it when an approach is dropped or you correct something. A lesson that is true everywhere gets proposed for the global rules or a skill.

On public repos the file is published with the rest of `docs/`, so names and client details stay out of it.

## 🔑 Settings per repo

| Name | Type | Needed for |
|---|---|---|
| `DOCKERHUB_USERNAME` | Variable | Docker Hub |
| `DOCKERHUB_TOKEN` | Secret | Docker Hub |
| `CODACY_PROJECT_TOKEN` | Secret | Coverage. Add the repo at codacy.com first, which also turns on its code quality checks |

All of these are optional. Without them, the pipeline skips that part and says so.

Release PRs need no token and no click to start their checks: step 08 starts them. GitHub may still show an **Approve workflows to run** button for its own duplicate runs. Ignore it.

## 🔓 Public or private

| | Public | Private, free GitHub plan |
|---|---|---|
| Branch and tag protection | Yes | No |
| CodeQL | Yes | No |
| GitHub Pages | Yes | No |
| Codacy | Free | Paid |
| Everything else | Yes | Yes |

## 🛟 If something tries to wipe the code

Each layer catches what the one before it misses.

| Layer | Where | What it stops |
|---|---|---|
| 1 | Claude guard, on your machine | Common delete and force-push commands, and git commands that wipe uncommitted work |
| 2 | GitHub, work branches | Force pushes, so a pushed commit can't be overwritten |
| 3 | GitHub, `pr-rules` check | PRs that delete more than a quarter of the files |
| 4 | GitHub, default branch | Deletion, force pushes and anything that skips a PR |
| 5 | GitHub, release tags | Deleting or moving a `v*` tag |

A pushed commit survives a local wipe, so push often. Work that was never pushed only has layer 1. The guard blocks `git reset --hard`, forced `git checkout` and `git switch`, and `git checkout` or `git restore` on a folder or pattern. Undoing one named file is still allowed. A work branch can still be deleted, because merged branches are cleaned up automatically. The release-please and Dependabot branches allow force pushes, because those bots rebuild them.

## 🔕 CVEs you can't fix

Trivy ignores CVEs that have no fix yet, so an unpatched Debian base won't block you. OSV reports every one. To accept one, add it to `osv-scanner.toml` with a reason and an `ignoreUntil` date.

## 🧱 Limits

- The Claude guard catches common delete commands, not every one. The GitHub rules above are the backstop, and only exist after `scripts/setup-repo.sh` has run.
- Anyone with admin rights on the repo can change those rules, including Claude if it is signed in as you.
- In other projects, `.claude/how-stephen-works.md` is a fallback for cloud sessions that can't reach GitHub. Edit the rules here, not there.
- Tests run Python out of the box. Other languages need a `run` line in `scripts/check.sh` that writes JUnit XML to `reports/`.
- Images are built for linux/amd64 only.
- Dependabot updates the pinned actions. The versions of gitleaks, OSV, Trivy, Semgrep and the Codacy uploader are set inside the workflow files and need updating by hand.
