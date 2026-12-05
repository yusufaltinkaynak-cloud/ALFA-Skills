#!/usr/bin/env python3
"""Add the measured note-taking section to a project's CLAUDE.md.

The section is the `notes` arm of the ALFA-Skills evaluation rounds 1-3
(evals/map/run_seq.py, NOTES_MD): a short request to keep notes plus guidance on what is
worth noting. Nothing else: no hooks, no hashes, no script runs after installation.

Commands (the project root is --root, CLAUDE_PROJECT_DIR or the current directory):
  install [--file NAME]  add the section to CLAUDE.md, created if missing (Claude Code reads
                         CLAUDE.md, not AGENTS.md); --file AGENTS.md for other agents
  print                  print the section, for agents whose instruction file has another name

Install never rewrites existing content: it appends (a whitespace-only file gets the
measured file), keeps the file's line endings
and BOM, does nothing if the section is present, and refuses files that are not UTF-8.
Python standard library only.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

TITLE = "Notes for this project"
# Byte-identical to the guidance measured as the `notes` arm (tests pin it by hash).
GUIDANCE = """Keep short notes in this file about this project that would help in a later session.

What is worth noting: facts you learned while working that cost real effort to find and
that a competent newcomer would likely get wrong. For example, the place that really owns
a behaviour when names mislead; the command that actually runs the tests or the app, with
required flags or environment; a trap (generated files, a cache to clear, an order of
operations); a coupling (changing X requires changing Y).

Do not note things the code, file names or README already say, file lists, guesses, or
task-specific details nobody needs again. One fact per note, one or two sentences.
"""
MARKER = GUIDANCE.splitlines()[0]
BOM = "﻿"


def new_file_text() -> str:
    """A fresh CLAUDE.md: exactly the measured file."""
    return f"# {TITLE}\n\n{GUIDANCE}"


def section_text() -> str:
    """The section appended to a file that already has content (second-level heading)."""
    return f"## {TITLE}\n\n{GUIDANCE}"


def install(root: Path, name: str = "CLAUDE.md") -> int:
    path = root / name
    if path.exists() and not path.is_file():
        print(f"{path.name} exists but is not a regular file; nothing written", file=sys.stderr)
        return 2
    if not path.exists():
        path.write_bytes(new_file_text().encode("utf-8"))
        print(f"created {path.name} with the notes section")
        return 0
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        print(f"{path.name} is not UTF-8; nothing written. Add the section by hand "
              f"(plain_notes.py print).", file=sys.stderr)
        return 2
    if MARKER in text.replace("\r\n", "\n"):
        print(f"{path.name} already has the notes section; nothing changed")
        return 0
    nl = "\r\n" if "\r\n" in text else "\n"
    bom, body = (BOM, text[1:]) if text.startswith(BOM) else ("", text)
    if not body.strip():
        # Empty (or whitespace-only) file: write the measured file itself.
        path.write_bytes((bom + new_file_text().replace("\n", nl)).encode("utf-8"))
        print(f"wrote the notes section to the empty {path.name}")
        return 0
    if body.endswith("\n\n") or body.endswith("\r\n\r\n"):
        sep = ""            # already a blank line before the section
    elif body.endswith("\n"):
        sep = nl            # one blank line between the old text and the heading
    else:
        sep = nl + nl       # last line had no line break
    with path.open("ab") as fh:
        fh.write((sep + section_text().replace("\n", nl)).encode("utf-8"))
    print(f"added the notes section to {path.name}")
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):   # paths may not fit the console code page
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", help="project root (default: CLAUDE_PROJECT_DIR or cwd)")
    ap.add_argument("--file", default="CLAUDE.md", help="instruction file in the root (default CLAUDE.md)")
    ap.add_argument("command", choices=("install", "print"))
    a = ap.parse_args(argv)
    if a.command == "print":
        sys.stdout.write(section_text())
        return 0
    if not a.file or a.file in (".", "..") or Path(a.file).name != a.file:
        print("--file takes a file name in the project root, not a path", file=sys.stderr)
        return 2
    root = Path(a.root or os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    return install(root, a.file)


if __name__ == "__main__":
    sys.exit(main())
