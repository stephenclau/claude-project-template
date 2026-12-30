# Requirements

One row per requirement. Every ID needs at least one passing test, or CI fails.
IDs 001 to 099 belong to the template. Start project requirements at REQ-101.

| ID | Requirement |
|---|---|
| REQ-001 | Claude cannot run commands that delete the code base, wipe uncommitted work or rewrite shared history |
| REQ-002 | PR titles follow the agreed prefixes |
| REQ-003 | CI fails when a requirement has no passing test, or a test has no requirement |
| REQ-004 | Workflow files are numbered with two digits and match their display names |
| REQ-005 | The pipeline detects the languages and Dockerfile in the repo |
| REQ-006 | GitHub blocks history loss on branches and release tags, even if the Claude guard is bypassed |
| REQ-017 | Every project says to name the skills it needs first, then look in skill-shelf, then the Claude plugin directory, then other public repos, and only then use judgment |
| REQ-018 | Every project has a place to record what didn't work, and Claude reads it before planning |
| REQ-010 | Cloud sessions load the latest rules, or the repo's copy when GitHub can't be reached |
| REQ-011 | A merged change to the rules, guard, skills, permissions or skill picker reaches the machine at the next session |
| REQ-007 | One request creates a repo that is personalized, pushed and protected, with no manual steps |
| REQ-008 | The global install adds the rules, guard and skill without losing existing settings |
| REQ-012 | Every step Claude takes on the machine, with its full output, shows in a live log |
| REQ-013 | The steps window shows Claude's reasoning summaries and the rule files loaded into its context |
| REQ-014 | Tokens, context use, cache hits, cost and speed show in the status line and a log |
| REQ-015 | One request opens a dashboard with windows for steps, commands, tests and metrics |
| REQ-016 | Test runs, logs and dashboard panes share one default look, the VS Code Dark+ colors, in every project |
| REQ-009 | Checks on a release PR start without a click or a token |
