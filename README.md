# Claude Project Template

Stephen Lau's personal template for Claude Code projects. Not affiliated with Anthropic.

Every new code project starts here, with the rules, tests, scans and releases already wired.

## 🚀 Start a project

1. Create a repo from this template on GitHub.
2. Add the settings in the table below.
3. Run `scripts/setup-repo.sh` once. It protects the default branch, sets merge rules and turns on Pages.
4. Tell Claude what you want to build. It fills in `CLAUDE.md`, `docs/requirements.md` and `docs/plan.md`.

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

## 🔑 Settings per repo

| Name | Type | Needed for |
|---|---|---|
| `RELEASE_PLEASE_TOKEN` | Secret | Starting checks on release PRs. Fine-grained token for this repo with read and write on Contents, Pull requests and Issues |
| `DOCKERHUB_USERNAME` | Variable | Docker Hub |
| `DOCKERHUB_TOKEN` | Secret | Docker Hub |
| `CODACY_PROJECT_TOKEN` | Secret | Coverage. Add the repo at codacy.com first, which also turns on its code quality checks |

Without the release token, close and reopen each release PR to start its checks. Without the others, the pipeline skips that part and says so.

## 🔓 Public or private

| | Public | Private, free GitHub plan |
|---|---|---|
| Branch protection | Yes | No |
| CodeQL | Yes | No |
| GitHub Pages | Yes | No |
| Codacy | Free | Paid |
| Everything else | Yes | Yes |

## 🔕 CVEs you can't fix

Trivy ignores CVEs that have no fix yet, so an unpatched Debian base won't block you. OSV reports every one. To accept one, add it to `osv-scanner.toml` with a reason and an `ignoreUntil` date.

## 🧱 Limits

- The Claude guard catches common delete commands, not every one. Branch protection is the backstop.
- `.claude/how-stephen-works.md` is a copy. When the global file changes, update the copy.
- Tests run Python out of the box. Other languages need a line in `scripts/check.sh` that writes JUnit XML to `reports/`.
- Images are built for linux/amd64 only.
- Dependabot updates the pinned actions. The versions of gitleaks, OSV, Trivy, Semgrep and the Codacy uploader are set inside the workflow files and need updating by hand.
