#!/usr/bin/env python3
"""Print a short map of a project's own rules before changing it (alfa-ultimate, step 2).

Usage: python scan.py [root]   (default: the current directory)

Reads files only; standard library only; output is capped. It lists:
  - documents and their rule-like lines (must / never / always / do not ...),
  - line-ending, encoding and platform settings (.gitattributes, .editorconfig, CI runners),
  - released versions (CHANGELOG headings),
  - helper functions worth reusing (privacy, config, migration, escaping, logging).
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "env", "dist", "build",
             ".agents", ".agent", "_agents", "_agent", ".claude", ".codex", ".idea", ".vscode",
             ".mypy_cache", ".pytest_cache", ".tox", "target"}
DOC_SUFFIXES = {".md", ".rst", ".txt"}
DOC_NAMES = {"README", "CONTRIBUTING", "SUPPORT", "SECURITY", "PRIVACY", "RULES", "AGENTS",
             "CLAUDE", "GEMINI", "STYLE", "SPEC", "DESIGN", "OPERATIONS", "RUNBOOK"}
RULE = re.compile(r"\b(must|never|always|do not|don't|required|only if|should not|shall|"
                  r"forbidden|not allowed|at least|at most)\b", re.I)
HELPER = re.compile(r"^\s*(?:async\s+)?def\s+((?:\w*_)?(?:scrub|redact|sanitize|anonymi[sz]e|mask|escape|quote|"
                    r"config|settings|load|save|migrat\w*|upgrade|setup|get_logger|logger)\w*)\s*\(", re.I)
MAX_DEPTH = 4        # folder levels below the root that are searched
MAX_FILE = 200_000
MAX_LINES = 120      # total output lines
MAX_SECTION = 40     # output lines per section


class Out:
    """Prints at most MAX_LINES lines in all, MAX_SECTION per section."""

    def __init__(self):
        self.total = 0
        self.section = 0
        self.cut = 0

    def head(self, text):
        self._flush_cut()
        self.section = 0
        print(text)
        self.total += 1

    def line(self, text):
        if self.total >= MAX_LINES or self.section >= MAX_SECTION:
            self.cut += 1
            return
        print(text)
        self.total += 1
        self.section += 1

    def _flush_cut(self):
        if self.cut:
            print(f"    ... {self.cut} more lines not shown")
            self.total += 1
            self.cut = 0


def walk(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        depth = len(Path(dirpath).relative_to(root).parts)
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and depth < MAX_DEPTH)
        for name in sorted(filenames):
            yield Path(dirpath) / name


def read(path: Path) -> str:
    try:
        if path.stat().st_size > MAX_FILE:
            return ""
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def is_doc(path: Path, root: Path) -> bool:
    if path.suffix.lower() not in DOC_SUFFIXES:
        return False
    rel = path.relative_to(root)
    stem = path.stem.upper()
    if path.suffix.lower() == ".txt" and stem not in DOC_NAMES:
        return False  # data files, requirements.txt and the like
    return len(rel.parts) <= 2 or stem in DOC_NAMES or "docs" in (p.lower() for p in rel.parts)


def main(argv: list[str]) -> int:
    # A console in a legacy code page cannot print every character of a project's docs.
    try:
        sys.stdout.reconfigure(errors="backslashreplace")
    except (AttributeError, ValueError):
        pass
    arg = argv[1] if len(argv) > 1 else "."
    root = Path(arg).resolve()
    if not root.is_dir():
        print(f"not a directory: {arg}", file=sys.stderr)
        return 2
    out = Out()
    files = list(walk(root))
    rel = lambda p: p.relative_to(root).as_posix()  # noqa: E731

    out.head("== Documents and their rule lines (read the ones that touch your change)")
    for f in files:
        if not is_doc(f, root):
            continue
        rules = [line.strip() for line in read(f).splitlines() if RULE.search(line)]
        out.line(f"- {rel(f)}" + (f"  ({len(rules)} rule lines)" if rules else ""))
        for line in rules[:6]:
            out.line(f"    {line[:160]}")

    out.head("== Platform, line endings, encoding")
    for f in files:
        name = f.name.lower()
        if name in (".gitattributes", ".editorconfig"):
            for line in read(f).splitlines():
                if line.strip() and not line.lstrip().startswith("#"):
                    out.line(f"- {rel(f)}: {line.strip()[:120]}")
        elif f.suffix.lower() in (".yml", ".yaml") and ".github" in f.parts:
            for line in read(f).splitlines():
                if re.search(r"runs-on|os:\s*\[|python-version", line):
                    out.line(f"- {rel(f)}: {line.strip()[:120]}")
    readme = next((f for f in files if f.name.lower().startswith("readme")), None)
    if readme:
        for line in read(readme).splitlines():
            if re.search(r"\b(windows|linux|macos|ubuntu|scp|cron|task scheduler|server)\b", line, re.I):
                out.line(f"- {rel(readme)}: {line.strip()[:140]}")

    out.head("== Released versions (old data and settings may exist)")
    for f in files:
        if f.stem.upper() in ("CHANGELOG", "HISTORY", "RELEASES", "NEWS"):
            heads = [line.strip() for line in read(f).splitlines() if line.startswith("#") and re.search(r"\d+\.\d+", line)]
            for line in heads[:6]:
                out.line(f"- {rel(f)}: {line[:100]}")

    out.head("== Helpers to reuse (privacy, config, migration, escaping, logging)")
    for f in files:
        if f.suffix != ".py" or f.name.startswith("test_") or "tests" in f.parts:
            continue
        for i, line in enumerate(read(f).splitlines(), 1):
            m = HELPER.match(line)
            if m:
                out.line(f"- {rel(f)}:{i}  {m.group(1)}()")
    out.head("== Next: read the documents above that touch your change, then the callers of what you edit.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
