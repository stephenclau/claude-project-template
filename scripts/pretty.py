#!/usr/bin/env python3
"""The default look for everything Stephen watches: test runs, logs and dashboard panes.

Colors what it reads on stdin like the VS Code Dark+ theme, line by line. Change the look
here and nowhere else.

The logs themselves stay plain text, so they can be searched and copied.
"""
import os
import re
import sys
import textwrap

COLORS = {
    "text": "d4d4d4", "dim": "858585", "keyword": "569cd6", "control": "c586c0", "string": "ce9178",
    "number": "b5cea8", "comment": "6a9955", "function": "dcdcaa", "type": "4ec9b0", "name": "9cdcfe",
    "good": "89d185", "bad": "f48771", "warn": "cca700",
}
RESET = "\033[0m"
CONTROL = "if|elif|else|then|fi|for|while|do|done|case|esac|return|import|from|try|except|finally|raise|with|yield|await|async|break|continue|switch|throw|catch|export"
KEYWORD = "def|class|function|const|let|var|lambda|not|and|or|is|None|True|False|null|true|false|self|this|new|type|interface|struct|enum|fn|func|pub|mut|use|package|public|private|static|void|set|local|echo|cd"
CODE = re.compile("|".join((
    r"(?P<name>\"[^\"\\]*\"(?=\s*:)|\$\{?\w+\}?)",
    r"(?P<string>\"(?:\\.|[^\"\\])*\"|(?<!\w)'(?:\\.|[^'\\])*')",
    r"(?P<comment>(?:(?<=\s)|^)(?:#|//)(?=[\s!]).*)",
    r"(?P<good>\bPASS(?:ED)?\b|\b\d+ passed\b|✅|✓)",
    r"(?P<bad>\b(?:FAIL(?:ED|URE)?|ERROR|Error|Traceback|NOT MET|NO TEST|PROBLEM)\b|\b[1-9]\d* (?:failed|errors?)\b|❌|✗)",
    r"(?P<warn>\b(?:WARN(?:ING)?|[Ww]arnings?|SKIPPED)\b|\b\d+ skipped\b)",
    rf"(?P<control>(?<![\w./-])(?:{CONTROL})(?![\w./-]))",
    rf"(?P<keyword>(?<![\w./-])(?:{KEYWORD})(?![\w./-])|(?<=\s)--?[A-Za-z][\w-]*)",
    r"(?P<function>\b[A-Za-z_]\w*(?=\())",
    r"(?P<type>(?<![\w/.])[\w.~-]*/[\w./~-]+)",
    r"(?P<number>(?<![\w.])\$?\d[\d,.]*(?:%|ms|s|k|M)?(?!\w))",
)))
HEADER = re.compile(r"^\[(\d\d:\d\d:\d\d) ([^\]]*)\]( .*)?$")
ESCAPE = re.compile(r"\033(?:\[[0-?]*[ -/]*[@-~]|\][^\a\033]*(?:\a|\033\\)|.)|[\x00-\x08\x0b-\x1a\x1c-\x1f]")


def paint(color, text, style=""):
    red, green, blue = (int(COLORS[color][i : i + 2], 16) for i in (0, 2, 4))
    return f"\033[{style}38;2;{red};{green};{blue}m{text}{RESET}" if text else ""


def prose(color, text, style=""):
    """Color a sentence, breaking it between words when it is wider than the window."""
    try:
        width = os.get_terminal_size(sys.stdout.fileno()).columns
    except OSError:
        return paint(color, text, style)
    return "\n".join(paint(color, part, style) for part in textwrap.wrap(text, max(width - 1, 20)) or [""])


def code(line):
    """Color one line of code, JSON, shell or program output."""
    out, end = [], 0
    table = line.startswith("| ")  # tables hold sentences, so "and" or "with" is not code there
    for match in CODE.finditer(line):
        if table and match.lastgroup in ("control", "keyword"):
            continue
        out += [paint("text", line[end : match.start()]), paint(match.lastgroup, match.group())]
        end = match.end()
    return "".join(out) + paint("text", line[end:])


def metrics(line):
    """Color the token numbers. Context and limits turn yellow at 60% and red at 85%."""
    parts = []
    for index, part in enumerate(line.split(" | ")):
        used = re.search(r"(?:context|limit) (\d+)", part)
        if index == 0:
            parts.append(paint("type", part, "1;"))
        elif used:
            level = int(used.group(1))
            parts.append(paint("bad" if level >= 85 else "warn" if level >= 60 else "good", part))
        else:
            parts.append(code(part))
    return paint("dim", " │ ").join(parts)


class Printer:
    """Remembers what kind of entry it is in, because entries run over several lines."""

    def __init__(self):
        self.kind = "code"

    def line(self, raw):
        colored = "\033[" in raw and re.search(r"\033\[[\d;]*m", raw)
        # Keep a program's own colors, and drop codes that could move the cursor or change the window.
        text = ESCAPE.sub(lambda m: m.group() if re.fullmatch(r"\033\[[\d;]*m", m.group()) else "", raw)
        header = HEADER.match(text)
        if header:
            self.kind = "code" if header[3] else "start"  # test runs have a title, not a first line
            title = paint("dim", header[1]) + " " + paint("type", header[2])
            rest = (header[3] or "").strip()
            return title + (" " + metrics(rest) if " | " in rest else paint("name", f" {rest}") if rest else "")
        if self.kind == "start" and text:
            return self.first(text)
        if self.kind == "comment":
            return prose("comment", text, "3;")
        if self.kind == "step":
            return prose("text", text)
        if self.kind == "diff" and text[:2] in ("+ ", "- "):
            return paint("good" if text[0] == "+" else "bad", text)
        return text + RESET if colored else code(text)

    def first(self, text):
        """Color the first line of an entry, which says what kind it is."""
        self.kind = "code"
        if text.startswith("$ "):
            command = re.match(r"\$ (\S+)(.*)", text)
            return paint("good", "$ ", "1;") + (paint("function", command[1]) + code(command[2]) if command else "")
        if text.startswith("reasoning: "):
            self.kind = "comment"
            return prose("comment", "∴ " + text[11:], "3;")
        if text.startswith("context loaded: "):
            return paint("control", "≡ context loaded: ") + paint("string", text[16:])
        result = re.match(r"(done|FAILED) (\S+)(.*)", text)
        if result:
            good = result[1] == "done"
            return paint("good" if good else "bad", f"{'✔' if good else '✘'} {result[1]} {result[2]}", "1;") + paint("dim", result[3])
        tool = re.match(r"([A-Z]\w+|mcp__\w+)( \{| /.*| ~.*)$", text)
        if tool:
            self.kind = "diff" if tool[1] in ("Edit", "Write") else "code"
            return paint("function", "● " + tool[1], "1;") + paint("string", tool[2])
        self.kind = "step"
        color = "bad" if text.startswith("❌") else "good" if text.startswith("✅") else "keyword" if text.startswith("▶") else "text"
        return prose(color, text, "1;" if color != "text" else "")


def main():
    printer = Printer()
    for raw in iter(sys.stdin.readline, ""):
        print(printer.line(raw.rstrip("\r\n")), flush=True)


if __name__ == "__main__":
    sys.stdin.reconfigure(errors="replace")
    try:
        main()
    except (KeyboardInterrupt, BrokenPipeError):
        pass
