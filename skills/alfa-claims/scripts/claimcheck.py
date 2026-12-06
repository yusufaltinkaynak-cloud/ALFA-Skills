#!/usr/bin/env python3
"""List sentences whose wording claims more than they show.

A sentence is flagged when it uses causal or comparative wording with no visible evidence
(no number, link, code path or citation), or absolute or verdict wording ("only", "all",
"supported", "significant", ...) with no citation; a bare number is not enough for those.
Code blocks, front matter and table separator rows are skipped. Every flagged sentence is a
question for the author ("where does this come from?"), not an error.

Usage: claimcheck.py FILE [FILE ...] [--strict]
  Markdown or plain text. Without --strict the exit code is 0; with --strict it is 1 when
  anything is flagged, 2 on a usage error. Python standard library only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

WORDS = [
    # cause
    r"because", r"due to", r"caused?", r"causes", r"leads? to", r"results? in", r"thanks to",
    # proof and verdicts
    r"proves?", r"proven", r"confirm(?:s|ed)?", r"demonstrates?", r"shows? that",
    r"supported", r"significant(?:ly)?", r"no effect", r"works?",
    # absolutes
    r"always", r"never", r"only", r"all", r"every", r"none", r"guarantee[sd]?",
    # comparisons
    r"cheaper", r"faster", r"better", r"best", r"more accurate", r"saves?",
]
TRIGGER = re.compile(r"\b(" + "|".join(WORDS) + r")\b", re.I)
# Absolute and verdict words are where summaries overclaim most; a bare number next to them
# ("the only significant saving (x0.83)") is not a source, so they need a citation.
STRONG = re.compile(r"\b(only|all|every|always|never|none|guarantee[sd]?|proves?|proven|"
                    r"supported|significant(?:ly)?|confirm(?:s|ed)?|best)\b", re.I)
CITATION = re.compile(r"\]\(|`[^`]+`|https?://|\(see |\[[^\]]+\]|docs/|results/|\bPR ?#\d+", re.I)
EVIDENCE = re.compile(r"\d|%|p\s*[=<]", re.I)
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\"'`*])")


BLOCK_START = re.compile(r"^(?:[-*+]\s|\d+[.)]\s|#|>|\|)")


def paragraphs(text: str):
    """Yield (first line number, text) for prose blocks; wrapped lines are joined.
    Code blocks, front matter and table separator rows are skipped; list items, headings,
    quotes and table rows each start a new block."""
    in_code = in_front = False
    start, buf = 0, []
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if i == 1 and line == "---":
            in_front = True
            continue
        if in_front:
            in_front = line != "---"
            continue
        if line.startswith(("```", "~~~")):
            in_code = not in_code
            if buf:
                yield start, " ".join(buf)
                buf = []
            continue
        if in_code:
            continue
        if not line or re.fullmatch(r"[|:\-\s]+", line) or BLOCK_START.match(line) or line.startswith("|"):
            if buf:
                yield start, " ".join(buf)
                buf = []
            if line and not re.fullmatch(r"[|:\-\s]+", line):
                start, buf = i, [line]
            continue
        if not buf:
            start = i
        buf.append(line)
    if buf:
        yield start, " ".join(buf)


def sentences(text: str):
    """Yield (line number of its block, sentence)."""
    for line, para in paragraphs(text):
        for part in SENT_SPLIT.split(para):
            if part.strip():
                yield line, part.strip()


def check(path: Path) -> list[str]:
    text = path.read_bytes().decode("utf-8-sig", errors="replace")
    out = []
    for line, s in sentences(text):
        if CITATION.search(s):
            continue
        m = STRONG.search(s) or (TRIGGER.search(s) if not EVIDENCE.search(s) else None)
        if m:
            snippet = s if len(s) <= 160 else s[:157] + "..."
            out.append(f"{path}:{line}: \"{m.group(1)}\": {snippet}")
    return out


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    argv = sys.argv[1:] if argv is None else argv
    strict = "--strict" in argv
    files = [a for a in argv if a != "--strict"]
    if not files or files[0] in ("-h", "--help"):
        print(__doc__)
        return 2 if not files else 0
    found = []
    for f in files:
        p = Path(f)
        if not p.is_file():
            print(f"not a file: {f}", file=sys.stderr)
            return 2
        found += check(p)
    for f in found:
        print(f)
    print(f"{len(found)} sentence(s) to check against their source")
    return 1 if strict and found else 0


if __name__ == "__main__":
    sys.exit(main())
