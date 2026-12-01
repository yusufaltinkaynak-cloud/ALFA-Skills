#!/usr/bin/env python3
"""Maintain a DECISIONS.md log (standard library only).

Commands:
  add       --title T --why W [--rejected "opt - reason" ...] [--by WHO] [--source S] [--date YYYY-MM-DD]
  supersede OLD_ID --by-entry NEW_ID
  search    QUERY            (case-insensitive, prints matching entries)
  list                       (id, status, title)

Options: --file PATH (default ./DECISIONS.md)
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

HEADER = "# Decision log\n\n<!-- One entry per decision. Never delete entries; supersede them. -->\n"
ENTRY_RE = re.compile(r"^## (D-\d{3,}): (.*)$", re.M)


def entries(text: str):
    matches = list(ENTRY_RE.finditer(text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        yield m.group(1), m.group(2), text[m.start():end]


def write_atomic(path: Path, content: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


def next_id(text: str) -> str:
    ids = [int(i[2:]) for i, _, _ in entries(text)]
    return f"D-{(max(ids) + 1) if ids else 1:03d}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="DECISIONS.md")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--title", required=True); a.add_argument("--why", required=True)
    a.add_argument("--rejected", action="append", default=[]); a.add_argument("--by", default="")
    a.add_argument("--source", default=""); a.add_argument("--date", default=dt.date.today().isoformat())
    s = sub.add_parser("supersede"); s.add_argument("old"); s.add_argument("--by-entry", required=True)
    q = sub.add_parser("search"); q.add_argument("query")
    sub.add_parser("list")
    args = ap.parse_args(argv)

    path = Path(args.file)
    text = path.read_text(encoding="utf-8") if path.exists() else HEADER

    if args.cmd == "add":
        dt.date.fromisoformat(args.date)  # validate absolute date
        for field in [args.title, args.why, args.by, args.source, *args.rejected]:
            if "\n" in field or "\r" in field:
                raise ValueError("fields must be single-line")
        new = next_id(text)
        rejected = "; ".join(args.rejected) or "none recorded"
        block = (f"\n## {new}: {args.title}\n- **Date:** {args.date}\n- **Status:** active\n"
                 f"- **Decided by:** {args.by or 'unknown'}\n- **Why:** {args.why}\n"
                 f"- **Rejected alternatives:** {rejected}\n- **Source:** {args.source or 'unknown'}\n")
        write_atomic(path, text.rstrip("\n") + "\n" + block)
        print(new)
    elif args.cmd == "supersede":
        ids = {i for i, _, _ in entries(text)}
        for needed in (args.old, args.by_entry):
            if needed not in ids:
                print(f"unknown id {needed}"); return 1
        parts = []
        for i, _, body in entries(text):
            if i == args.old:
                body = re.sub(r"- \*\*Status:\*\* .*", f"- **Status:** superseded by {args.by_entry}", body, count=1)
            parts.append(body)
        write_atomic(path, text[: ENTRY_RE.search(text).start()] + "".join(parts))
        print(f"{args.old} superseded by {args.by_entry}")
    elif args.cmd == "search":
        hits = [b for _, _, b in entries(text) if args.query.lower() in b.lower()]
        print("\n".join(hits) if hits else "no matching decision recorded")
    else:
        for i, title, body in entries(text):
            st = re.search(r"\*\*Status:\*\* (.*)", body)
            print(f"{i} [{st.group(1) if st else '?'}] {title}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
