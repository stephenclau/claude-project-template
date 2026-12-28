import os
import re
import subprocess

import pytest
from test_guardrails import ROOT


@pytest.mark.req("REQ-016")
def test_windows_are_colored_like_vs_code():
    log = """
[10:00:00 my-app abcd]
▶ Step 1/2: run the tests
[10:00:01 my-app abcd]
reasoning: tests first
[10:00:02 my-app abcd]
$ pytest -v "tests/a.py"
[10:00:03 my-app abcd]
FAILED Bash in 1.2s
tests/a.py::test_x PASSED
own \033[31mred\033[0m\033[2J\033]0;title\a end
[10:00:04 my-app abcd]
Edit /x/a.py
- old = 1
+ new = 2
[10:00:05 my-app] tests
tests/b.py::test_y FAILED
| REQ-101 | Fast and safe | NOT MET |
"""
    run = subprocess.run(["python3", ROOT / "scripts/pretty.py"], input=log, check=True, capture_output=True, text=True)
    out = run.stdout
    assert re.sub(r"\033\[[\d;]*m", "", out).count("\n") == log.count("\n")

    def color(rgb, text):
        red, green, blue = (int(rgb[i : i + 2], 16) for i in (0, 2, 4))
        return f"38;2;{red};{green};{blue}m{text}" in out

    assert color("569cd6", "▶ Step 1/2") and color("6a9955", "∴ tests first")
    assert color("dcdcaa", "pytest") and color("569cd6", "-v") and color("ce9178", '"tests/a.py"')
    assert color("f48771", "✘ FAILED Bash") and color("f48771", "FAILED") and color("89d185", "PASSED")
    assert color("f48771", "- old = 1") and color("89d185", "+ new = 2")
    assert "Fast and safe" in out and color("f48771", "NOT MET")
    assert "own \033[31mred\033[0m end" in out  # keeps colors, drops codes that clear the screen or rename it


@pytest.mark.req("REQ-016")
@pytest.mark.parametrize("ci,colored", [("true", True), ("", False)])
def test_every_check_gets_the_default_look(tmp_path, ci, colored):
    (tmp_path / "scripts").mkdir()
    for name in ("check.sh", "pretty.py"):
        (tmp_path / "scripts" / name).write_bytes((ROOT / "scripts" / name).read_bytes())
    script = (tmp_path / "scripts/check.sh").read_text()
    head, checks = script.split("\n}\n")
    commands = [line for line in checks.replace("\\\n", "").splitlines() if line]
    assert commands.pop() == 'exit "$status"'
    assert commands and all(line.startswith("run ") for line in commands), "start every check with run"

    # A new check, added the same way, in place of the real ones.
    fake = head + "\n}\nrun lint sh -c 'echo a.py::test_x PASSED; exit 3'\nrun later echo ok\nexit \"$status\"\n"
    (tmp_path / "scripts/check.sh").write_text(fake)
    logs = tmp_path / "claude/logs"
    logs.mkdir(parents=True)
    env = os.environ | {"GITHUB_ACTIONS": ci, "CLAUDE_CONFIG_DIR": str(logs.parent)}
    run = subprocess.run(["bash", tmp_path / "scripts/check.sh"], env=env, capture_output=True, text=True)
    assert run.returncode == 1 and "ok" in run.stdout
    assert ("38;2;137;209;133mPASSED" in run.stdout) is colored
    log = (logs / "tests.log").read_text()
    assert "] lint\na.py::test_x PASSED\n" in log and "\033" not in log
