"""Tests for global/. new-repo.sh leaves this file and global/ out of new projects."""
import json
import os
import re
import subprocess

import pytest
from test_guardrails import ROOT

NEW_REPO = ROOT / "global/skills/new-repo/new-repo.sh"


@pytest.fixture
def env(tmp_path):
    """A home folder, a copy of the template to clone, and a stand-in for GitHub."""
    template = tmp_path / "template"
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, check=True, capture_output=True, text=True)
    for name in files.stdout.splitlines():
        if (ROOT / name).exists():
            (template / name).parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["cp", "-p", ROOT / name, template / name], check=True)
    shelf = tmp_path / "shelf"
    (shelf / "skills/pick").mkdir(parents=True)
    (shelf / "skills/pick/SKILL.md").write_text("first picker")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    for repo in (template, shelf):
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "x"]):
            subprocess.run([*git, *args], cwd=repo, check=True)
    (tmp_path / "bin").mkdir()
    gh = tmp_path / "bin/gh"
    gh.write_text(f"""#!/bin/sh
echo "$*" >> {tmp_path}/log
case "$*" in
  "auth status"*) exit 0 ;;
  "repo view me/"*) exit 1 ;;
  *isPrivate*) echo false ;;
  *nameWithOwner*) echo me/new-app ;;
  *.id*) echo 1+me@users.noreply.github.com ;;
  "api user"*) echo me ;;
  *rulesets*--input*) cat > /dev/null; [ -z "$NO_RULES" ] ;;
esac
""")
    gh.chmod(0o755)
    (tmp_path / "home").mkdir()
    return {
        "PATH": f"{tmp_path}/bin:{os.environ['PATH']}",
        "HOME": str(tmp_path / "home"),
        "TEMPLATE_URL": f"file://{template}",
        "SHELF_URL": f"file://{shelf}",
        "GIT_CONFIG_NOSYSTEM": "1",
        "CLAUDE_CODE_REMOTE": "",
    }


@pytest.mark.req("REQ-007")
@pytest.mark.parametrize("visibility,no_rules", [("--public", ""), ("--private", "1")])
def test_creates_a_clean_project(env, tmp_path, visibility, no_rules):
    text = 'Track "BBQ" cooks & rubs'
    run = subprocess.run([NEW_REPO, "new-app", visibility, text], env=env | {"NO_RULES": no_rules}, capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert "DONE https://github.com/me/new-app" in run.stdout
    assert ("WARN" in run.stdout) is bool(no_rules)
    project = tmp_path / "home/projects/new-app"
    assert (project / "README.md").read_text().startswith(f"# new-app\n\n{text}\n")
    assert "CHANGE ME" not in (project / "CLAUDE.md").read_text()
    assert json.loads((project / ".release-please-manifest.json").read_text()) == {}
    for gone in ("CHANGELOG.md", "global", "tests/test_global.py"):
        assert not (project / gone).exists()
    log = subprocess.run(["git", "log", "--format=%s|%ae"], cwd=project, check=True, capture_output=True, text=True)
    assert log.stdout == "chore: start from project template|1+me@users.noreply.github.com\n"
    calls = (tmp_path / "log").read_text()
    assert f"repo create me/new-app {visibility} --description {text} --source . --push" in calls
    logs = tmp_path / "home/.claude/logs"
    logs.mkdir(parents=True)
    checks = subprocess.run([project / "scripts/check.sh"], env=os.environ | {"PYTEST_ADDOPTS": "", "CLAUDE_CONFIG_DIR": str(logs.parent)}, capture_output=True, text=True)
    assert checks.returncode == 0, checks.stdout
    assert "test_blocks_destructive" in (logs / "tests.log").read_text()


@pytest.mark.req("REQ-007")
def test_cloud_session_creates_a_private_repo_and_leaves_the_push(env, tmp_path):
    cloud = env | {"CLAUDE_CODE_REMOTE": "true"}
    assert subprocess.run([NEW_REPO, "new-app", "--public", "x"], env=cloud, capture_output=True).returncode == 1
    assert not (tmp_path / "log").exists()
    run = subprocess.run([NEW_REPO, "new-app", "--private", "An app"], env=cloud, capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    project = tmp_path / "home/projects/new-app"
    assert f"NEXT attach me/new-app to this session, then run: git -C {project} push" in run.stdout
    assert subprocess.run(["git", "status", "--porcelain"], cwd=project, capture_output=True, text=True, check=True).stdout == ""
    calls = (tmp_path / "log").read_text()
    assert "api user/repos -f name=new-app -F private=true -f description=An app" in calls
    assert "auth status" not in calls and "repo create" not in calls


@pytest.mark.req("REQ-007")
@pytest.mark.parametrize("args", [["Bad Name", "--public", "x"], ["../up", "--public", "x"], ["ok", "", "x"], ["ok", "--public", ""]])
def test_rejects_bad_input_before_touching_github(env, tmp_path, args):
    assert subprocess.run([NEW_REPO, *args], env=env, capture_output=True).returncode == 1
    assert not (tmp_path / "log").exists()


@pytest.mark.req("REQ-007")
def test_never_overwrites_a_folder(env, tmp_path):
    keep = tmp_path / "home/projects/new-app/keep.txt"
    keep.parent.mkdir(parents=True)
    keep.write_text("mine")
    assert subprocess.run([NEW_REPO, "new-app", "--public", "x"], env=env, capture_output=True).returncode == 1
    assert keep.read_text() == "mine"


def install(env):
    subprocess.run([ROOT / "global/install.sh"], env=env, check=True, capture_output=True)


@pytest.mark.req("REQ-008")
def test_install_merges_and_repeats_safely(env, tmp_path):
    claude = tmp_path / "home/.claude"
    (claude / "skills/new-repo").mkdir(parents=True)
    (claude / "skills/new-repo/SKILL.md").write_text("old skill")
    (claude / "settings.json").write_text('{"model": "opus", "verbose": false, "statusLine": {"type": "command", "command": "mine"}, "permissions": {"allow": ["Bash(mine *)", "WebFetch"]}}')
    (claude / "CLAUDE.md").write_text("old rules")
    install(env)
    first = (claude / "settings.json").read_text()
    install(env)
    assert (claude / "settings.json").read_text() == first
    assert (claude / "backup/CLAUDE.md").read_text() == "old rules"
    assert (claude / "backup/new-repo/SKILL.md").read_text() == "old skill"
    assert not (claude / "skills/new-repo.backup").exists()
    settings = json.loads(first)
    assert settings["statusLine"] == {"type": "command", "command": "mine"} and settings["verbose"] is False
    assert settings["model"] == "opus" and "Bash(mine *)" in settings["permissions"]["allow"]
    assert "Bash(rm -r *)" in settings["permissions"]["deny"]
    hook = settings["hooks"]["PreToolUse"][0]["hooks"][0]
    blocked = subprocess.run([hook["command"], *hook["args"]], input='{"tool_input":{"command":"rm -rf ."}}', text=True, capture_output=True)
    assert blocked.returncode == 2
    assert os.access(claude / "skills/new-repo/new-repo.sh", os.X_OK)
    assert (claude / "CLAUDE.md").read_text() == (ROOT / ".claude/how-stephen-works.md").read_text()


def send(env, settings, event, **fields):
    """Run the hooks the way Claude Code does. They must stay silent and never fail."""
    hook = settings["hooks"][event][-1]["hooks"][0]
    data = json.dumps({"hook_event_name": event, "cwd": "/x/my-app", "session_id": "abcdef", **fields})
    run = subprocess.run([hook["command"], *hook["args"]], env=env, input=data, text=True, capture_output=True)
    assert (run.returncode, run.stdout, run.stderr) == (0, "", "")


@pytest.mark.req("REQ-012")
def test_live_log_shows_each_step_with_its_output(env, tmp_path):
    install(env)
    claude = tmp_path / "home/.claude"
    settings = json.loads((claude / "settings.json").read_text())
    assert settings["verbose"] is True
    bash = {"tool_name": "Bash", "tool_input": {"command": "pytest -v"}}
    send(env, settings, "MessageDisplay", delta="▶ Step 1/2: run the tests")
    send(env, settings, "PreToolUse", **bash)
    send(env, settings, "PostToolUse", **bash, duration_ms=2345, tool_response={"stdout": "test_a PASSED", "stderr": "a warning"})
    send(env, settings, "PostToolUseFailure", **bash, error="Exit code 1", agent_type="Explore", agent_id="123456")
    send(env, settings, "PreToolUse")  # malformed: must not block Claude
    log = claude / "logs/live.log"
    text = log.read_text(encoding="utf-8")
    parts = ["my-app abcd]", "▶ Step 1/2", "$ pytest -v", "done Bash in 2.3s\ntest_a PASSED\na warning", "Explore 1234]", "FAILED Bash\nExit code 1"]
    places = [text.index(part) for part in parts]
    assert places == sorted(places)
    assert log.stat().st_mode & 0o777 == 0o600

    log.write_text("x" * 5_000_001)
    send(env, settings, "PreToolUse", **bash)
    assert log.stat().st_size < 1000 and (claude / "logs/live.log.1").exists()


@pytest.mark.req("REQ-013")
def test_steps_window_shows_reasoning_and_context(env, tmp_path):
    install(env)
    claude, transcript = tmp_path / "home/.claude", tmp_path / "t.jsonl"
    settings = json.loads((claude / "settings.json").read_text())
    assert settings["showThinkingSummaries"] is True

    def think(text):
        record = {"type": "assistant", "message": {"content": [{"type": "thinking", "thinking": text}]}}
        with transcript.open("a") as out:
            out.write(json.dumps(record) + "\n")

    fields = {"transcript_path": str(transcript)}
    send(env, settings, "InstructionsLoaded", file_path="/x/my-app/CLAUDE.md", **fields)
    think("Tests first, because é")
    send(env, settings, "PreToolUse", tool_name="Bash", tool_input={"command": "ls"}, **fields)
    think("Last thought")
    with transcript.open("a") as out:
        out.write('{"half written')
    send(env, settings, "Stop", **fields)
    send(env, settings, "Stop", **fields)
    steps = (claude / "logs/steps.log").read_text(encoding="utf-8")
    assert "context loaded: /x/my-app/CLAUDE.md" in steps and "$ ls" not in steps
    assert steps.count("reasoning: Tests first, because é") == steps.count("reasoning: Last thought") == 1

    # A background agent's steps come from its own transcript.
    transcript = tmp_path / "t/subagents/agent-a1.jsonl"
    transcript.parent.mkdir(parents=True)
    content = [{"type": "text", "text": "▶ Step 1/1: from the agent"}]
    transcript.write_text(json.dumps({"type": "assistant", "message": {"content": content}}) + "\n")
    send(env, settings, "SubagentStop", agent_id="a1", agent_type="helper", **fields)
    assert "helper a1]\n▶ Step 1/1: from the agent" in (claude / "logs/steps.log").read_text(encoding="utf-8")


@pytest.mark.req("REQ-014")
def test_status_line_shows_and_logs_tokens_and_cost(env, tmp_path):
    install(env)
    claude = tmp_path / "home/.claude"
    command = json.loads((claude / "settings.json").read_text())["statusLine"]["command"]
    usage = {"input_tokens": 1200, "output_tokens": 250, "cache_read_input_tokens": 15000, "cache_creation_input_tokens": 300}
    data = {
        "cwd": "/x/my-app", "session_id": "abcdef", "model": {"display_name": "Opus"},
        "context_window": {"used_percentage": 8, "context_window_size": 200000, "current_usage": usage},
        "cost": {"total_cost_usd": 0.5, "total_api_duration_ms": 2300}, "prompt_cache": {"hit_ratio": 0.91},
        "rate_limits": {"five_hour": {"used_percentage": 20}},
    }

    def show(event):
        shown = subprocess.run(command, shell=True, env=env, input=json.dumps(event), text=True, capture_output=True).stdout
        return re.sub(r"\033\[[\d;]*m", "", shown).replace("│", "|")

    line = "Opus | context 8% of 200.0k | last call 16.5k in (15.0k cached), 250 out | cache hits 91% | $0.50 est. | 2s model time | 5h limit 20%\n"
    assert show(data) == show(data) == line
    assert (claude / "logs/metrics.log").read_text().count(line) == 1
    assert show({"model": {"display_name": "Opus"}, "context_window": {"used_percentage": None, "current_usage": None}}) == "Opus\n"


@pytest.mark.req("REQ-015")
def test_dashboard_opens_four_windows_once(env, tmp_path):
    install(env)
    env |= {"TMUX_TMPDIR": str(tmp_path), "TERM": "xterm"}
    env.pop("TMUX", None)
    watch = tmp_path / "home/.claude/skills/watch/watch.sh"
    try:
        for _ in range(2):
            subprocess.run([watch], env=env, check=True, capture_output=True)
        panes = subprocess.run(["tmux", "-L", "claude-watch", "list-panes", "-s", "-t", "claude-watch", "-F", "#{pane_title}|#{pane_start_command}"], env=env, check=True, capture_output=True, text=True).stdout
    finally:
        subprocess.run(["tmux", "-L", "claude-watch", "kill-server"], env=env, capture_output=True)
    assert len(panes.splitlines()) == 4
    assert all("scripts/pretty.py" in line for line in panes.splitlines()), "every pane uses the default look"
    for title, log in (("STEPS", "steps"), ("COMMANDS", "live"), ("TESTS", "tests"), ("TOKENS", "metrics")):
        assert any(line.startswith(title) and f"/{log}.log" in line for line in panes.splitlines()), panes


@pytest.mark.req("REQ-011")
def test_merged_changes_arrive_at_the_next_session(env, tmp_path):
    install(env)
    claude, template = tmp_path / "home/.claude", tmp_path / "template"
    settings = json.loads((claude / "settings.json").read_text())
    settings["permissions"]["allow"].append("Bash(mine *)")
    (claude / "settings.json").write_text(json.dumps(settings))
    hook = settings["hooks"]["SessionStart"][0]["hooks"][0]

    def session():
        run = subprocess.run([hook["command"], *hook["args"]], env=env, input="{}", text=True, capture_output=True)
        assert run.returncode == 0
        return run.stdout

    assert session() == ""
    rules = template / ".claude/how-stephen-works.md"
    rules.write_text(rules.read_text() + "\n- A brand new rule.\n")
    permissions = json.loads((template / ".claude/settings.json").read_text())
    permissions["permissions"]["allow"].remove("Bash(cargo *)")
    permissions["permissions"]["deny"].append("Bash(new *)")
    (template / ".claude/settings.json").write_text(json.dumps(permissions))
    (template / "global/skills/later").mkdir()
    (template / "global/skills/later/SKILL.md").write_text("x")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    for args in (["add", "-A"], ["commit", "-qm", "y"]):
        subprocess.run([*git, *args], cwd=template, check=True)
    assert "A brand new rule." in session()
    assert "A brand new rule." in (claude / "CLAUDE.md").read_text()
    assert (claude / "skills/later/SKILL.md").exists()
    after = json.loads((claude / "settings.json").read_text())["permissions"]
    assert "Bash(cargo *)" not in after["allow"] and "Bash(mine *)" in after["allow"]
    assert "Bash(new *)" in after["deny"]

    template.rename(tmp_path / "gone")
    assert "Using the last copy" in session()
    assert "A brand new rule." in (claude / "CLAUDE.md").read_text()


@pytest.mark.req("REQ-011")
def test_picker_changes_arrive_without_a_template_change(env, tmp_path):
    install(env)
    shelf, linked = tmp_path / "shelf", tmp_path / "home/.claude/skills/skill-shelf"
    assert (linked / "skills/pick/SKILL.md").read_text() == "first picker"

    def session():
        return subprocess.run([ROOT / "global/shelf.sh"], env=env, check=True, capture_output=True, text=True).stdout

    assert session() == ""
    (shelf / "skills/pick/SKILL.md").write_text("better picker")
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-qam", "y"], cwd=shelf, check=True)
    hook = json.loads((tmp_path / "home/.claude/settings.json").read_text())["hooks"]["SessionStart"][0]["hooks"][0]
    run = subprocess.run([hook["command"], *hook["args"]], env=env, input="{}", text=True, capture_output=True)
    assert "skill picker just changed" in run.stdout
    assert (linked / "skills/pick/SKILL.md").read_text() == "better picker"

    shelf.rename(tmp_path / "shelf-gone")
    assert "Using the last copy" in session()
    assert (linked / "skills/pick/SKILL.md").read_text() == "better picker"


@pytest.mark.req("REQ-011")
def test_install_works_when_the_picker_cannot_be_downloaded(env, tmp_path):
    install(env | {"SHELF_URL": f"file://{tmp_path}/nowhere"})
    skills = tmp_path / "home/.claude/skills"
    assert (skills / "new-repo/SKILL.md").exists() and not (skills / "skill-shelf").exists()
