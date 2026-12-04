#!/usr/bin/env python3
"""Keep a small, verified project map in the repository and update it note by note.

The map (default .alfa/map.md) holds short notes an agent learned while working:
where things live, how to run things, traps. Each note records the files it rests on
with a content hash, so a later session can tell which notes may be stale instead of
re-reading the whole project or trusting old notes blindly.

There is deliberately no command that rewrites the whole map: notes are added,
edited, confirmed or dropped one at a time. Lines the tool does not manage (prose a
person wrote) are kept as they are.

Commands (run from the project root, or pass --root; relative paths are taken
relative to the root):
  show [--for PATH ...] [--section S] [--grep TEXT] [--stale]   print matching notes only
  check [--files PATH ...]        list stale/missing anchors; exit 1 if any
  add TEXT --files PATH ... [--section S]                      append a note
  edit ID [--text TEXT] [--files PATH ...]                     change one note, re-hash
  confirm ID                      re-hash a note's files after checking it still holds
  drop ID --reason TEXT           remove a note (reason goes to the change log section)
  stats                           size and staleness summary

Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, unquote

DEFAULT_MAP = Path(".alfa") / "map.md"
HEADER = (
    "# Project map\n\n"
    "Notes learned while working on this project, each anchored to the files it rests on.\n"
    "Maintained with alfa-map (`map.py`): add or edit single notes, never rewrite the file.\n"
    "A note whose files changed since it was written is shown as STALE: verify before trusting it.\n"
)
DROPPED = "Dropped notes"
GENERAL = "General"
NOTE_RE = re.compile(r"^- \*\*(N\d+)\*\* (.*?) <!-- files: (.*?) \| (\d{4}-\d{2}-\d{2}) -->\s*$")
NOTE_START_RE = re.compile(r"^- \*\*N\d+\*\*")
NEXT_RE = re.compile(r"^<!-- alfa-map next-id: N(\d+) -->\s*$")
CONFLICT_RE = re.compile(r"^(<{7}|={7}|>{7})( |$)")
SKIP_DIRS = {"__pycache__", "node_modules"}
MAX_NOTES = 100          # beyond this the map is turning into the overview that does not help
MAX_NOTE_CHARS = 400


class MapError(SystemExit):
    pass


@dataclass
class Note:
    id: str
    text: str
    anchors: list[tuple[str, str]]     # (relative posix path, hash or "-")
    date: str
    section: str

    def line(self) -> str:
        files = " ".join(f"{quote(p, safe='/')}#{h}" for p, h in self.anchors)
        return f"- **{self.id}** {self.text} <!-- files: {files} | {self.date} -->"


@dataclass
class Map:
    path: Path
    root: Path
    preamble: list[str] = field(default_factory=list)       # lines before the first section
    sections: list[str] = field(default_factory=list)
    extra: dict[str, list[str]] = field(default_factory=dict)  # unmanaged lines per section
    notes: list[Note] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)
    next_n: int = 1

    # ---------- io ----------
    @classmethod
    def load(cls, root: Path, path: Path) -> "Map":
        m = cls(path=path, root=root)
        if not path.exists():
            m.preamble = HEADER.rstrip("\n").split("\n")
            return m
        section = None
        seen: dict[str, int] = {}
        for i, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if CONFLICT_RE.match(raw):
                raise MapError(f"error: {path.name} line {i} has a merge conflict marker; resolve it first")
            nx = NEXT_RE.match(raw)
            if nx:
                m.next_n = max(m.next_n, int(nx.group(1)))
                continue
            if raw.startswith("## "):
                section = " ".join(raw[3:].split())
                if section != DROPPED and section not in m.sections:
                    m.sections.append(section)
                continue
            if section == DROPPED:
                if raw.strip():
                    m.dropped.append(raw)
                continue
            mt = NOTE_RE.match(raw)
            if mt:
                nid = mt.group(1)
                if nid in seen:
                    raise MapError(f"error: note id {nid} appears on lines {seen[nid]} and {i}; "
                                   "renumber one of them by hand (e.g. after a merge)")
                seen[nid] = i
                sec = section or GENERAL
                if sec not in m.sections:
                    m.sections.insert(0, sec) if section is None else m.sections.append(sec)
                anchors = []
                for tok in mt.group(3).split():
                    p, _, h = tok.rpartition("#")
                    anchors.append((unquote(p), h))
                m.notes.append(Note(nid, mt.group(2), anchors, mt.group(4), sec))
            elif NOTE_START_RE.match(raw):
                raise MapError(f"error: {path.name} line {i} looks like a note but cannot be read "
                               "(expected '- **N<n>** text <!-- files: path#hash | YYYY-MM-DD -->'); fix it first")
            elif section is None:
                m.preamble.append(raw)
            else:
                m.extra.setdefault(section, []).append(raw)
        used = [int(n.id[1:]) for n in m.notes] + [int(x) for x in re.findall(r"\*\*N(\d+)\*\*", "\n".join(m.dropped))]
        m.next_n = max([m.next_n] + [u + 1 for u in used])
        while m.preamble and not m.preamble[-1].strip():
            m.preamble.pop()
        return m

    def save(self) -> None:
        out = list(self.preamble) + [f"<!-- alfa-map next-id: N{self.next_n} -->"]
        for s in self.sections:
            ns = [n for n in self.notes if n.section == s]
            ex = [x for x in self.extra.get(s, [])]
            while ex and not ex[-1].strip():
                ex.pop()
            while ex and not ex[0].strip():
                ex.pop(0)
            if ns or ex:
                out += ["", f"## {s}"] + [n.line() for n in ns] + ex
        if self.dropped:
            out += ["", f"## {DROPPED}"] + self.dropped[-30:]   # ids stay unique via next-id
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")

    # ---------- helpers ----------
    def rel(self, p: str) -> str:
        q = Path(p)
        q = q if q.is_absolute() else (self.root / q)
        try:
            r = q.resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            raise MapError(f"error: {p} is outside the project root {self.root}")
        if r in ("", "."):
            raise MapError("error: anchor a note to specific files or folders, not the whole project")
        return r

    def digest(self, rel: str) -> str:
        f = self.root / rel
        if not f.exists():
            return "-"
        if f.is_dir():
            names = sorted(
                x.relative_to(f).as_posix() for x in f.rglob("*")
                if x.is_file() and not any(part.startswith(".") or part in SKIP_DIRS
                                           for part in x.relative_to(f).parts))
            data = "\n".join(names).encode()
        else:
            data = f.read_bytes().replace(b"\r\n", b"\n")
        return hashlib.sha256(data).hexdigest()[:10]

    def status(self, n: Note) -> str:
        worst = "ok"
        for p, h in n.anchors:
            now = self.digest(p)
            if now == "-":
                return "MISSING"
            if now != h:
                worst = "STALE"
        return worst

    def get(self, nid: str) -> Note:
        for n in self.notes:
            if n.id == nid:
                return n
        raise MapError(f"error: no note {nid}")

    def new_id(self) -> str:
        nid = f"N{self.next_n}"
        self.next_n += 1
        return nid


def clean_text(text: str) -> str:
    t = " ".join(text.split())
    if not t:
        raise MapError("error: empty note")
    if "<!--" in t or "-->" in t:
        raise MapError("error: note text may not contain HTML comments")
    if len(t) > MAX_NOTE_CHARS:
        raise MapError(f"error: note is {len(t)} chars; keep it under {MAX_NOTE_CHARS} (one fact per note)")
    return t


def touches(n: Note, paths: list[str]) -> bool:
    for a, _ in n.anchors:
        for p in paths:
            if a == p or a.startswith(p.rstrip("/") + "/") or p.startswith(a.rstrip("/") + "/"):
                return True
    return False


def fmt(m: Map, n: Note) -> str:
    st = m.status(n)
    flag = "" if st == "ok" else f" [{st}]"
    return f"{n.id}{flag} ({n.section}) {n.text}  <- {', '.join(p for p, _ in n.anchors)}"


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=".", help="project root (default: current directory)")
    ap.add_argument("--map", help="map file (default: <root>/.alfa/map.md)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show"); s.add_argument("--for", dest="for_", nargs="+"); s.add_argument("--section")
    s.add_argument("--grep"); s.add_argument("--stale", action="store_true")
    c = sub.add_parser("check"); c.add_argument("--files", nargs="+")
    a = sub.add_parser("add"); a.add_argument("text"); a.add_argument("--files", nargs="+", required=True)
    a.add_argument("--section", default=GENERAL)
    e = sub.add_parser("edit"); e.add_argument("id"); e.add_argument("--text"); e.add_argument("--files", nargs="+")
    k = sub.add_parser("confirm"); k.add_argument("id")
    d = sub.add_parser("drop"); d.add_argument("id"); d.add_argument("--reason", required=True)
    sub.add_parser("stats")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    m = Map.load(root, Path(args.map).resolve() if args.map else root / DEFAULT_MAP)
    today = dt.date.today().isoformat()

    if args.cmd == "show":
        ns = m.notes
        if args.for_:
            want = [m.rel(p) for p in args.for_]
            ns = [n for n in ns if touches(n, want)]
        if args.section:
            ns = [n for n in ns if n.section.lower() == " ".join(args.section.split()).lower()]
        if args.grep:
            g = args.grep.lower()
            ns = [n for n in ns if g in n.text.lower() or any(g in p.lower() for p, _ in n.anchors)]
        if args.stale:
            ns = [n for n in ns if m.status(n) != "ok"]
        if not m.notes:
            print("no map notes yet")
        for n in ns:
            print(fmt(m, n))
        return 0

    if args.cmd == "check":
        ns = m.notes
        if args.files:
            want = [m.rel(p) for p in args.files]
            ns = [n for n in ns if touches(n, want)]
        bad = [n for n in ns if m.status(n) != "ok"]
        for n in bad:
            print(fmt(m, n))
        print(f"{len(bad)} of {len(ns)} notes need checking" if bad else f"all {len(ns)} notes current")
        return 1 if bad else 0

    if args.cmd == "add":
        text = clean_text(args.text)
        anchors = []
        for p in args.files:
            r = m.rel(p)
            h = m.digest(r)
            if h == "-":
                raise MapError(f"error: {p} does not exist; anchor notes to real files")
            anchors.append((r, h))
        dup = [n for n in m.notes if n.text.lower() == text.lower()]
        if dup:
            raise MapError(f"error: same note exists as {dup[0].id}; use edit or confirm")
        sec = " ".join(args.section.split()) or GENERAL
        if sec == DROPPED:
            raise MapError("error: reserved section name")
        if sec not in m.sections:
            m.sections.append(sec)
        n = Note(m.new_id(), text, anchors, today, sec)
        m.notes.append(n)
        m.save()
        print(f"added {n.id}")
        if len(m.notes) > MAX_NOTES:
            print(f"warning: {len(m.notes)} notes; drop ones that are obvious from the code", file=sys.stderr)
        return 0

    if args.cmd in ("edit", "confirm"):
        n = m.get(args.id)
        if args.cmd == "edit":
            if args.text is None and args.files is None:
                raise MapError("error: edit needs --text and/or --files")
            if args.text is not None:
                n.text = clean_text(args.text)
            if args.files is not None:
                n.anchors = [(m.rel(p), "") for p in args.files]
        new = []
        for p, _ in n.anchors:
            h = m.digest(p)
            if h == "-":
                raise MapError(f"error: {p} no longer exists; edit --files or drop {n.id}")
            new.append((p, h))
        n.anchors, n.date = new, today
        m.save()
        print(f"confirmed {n.id}" if args.cmd == "confirm" else f"edited {n.id}")
        return 0

    if args.cmd == "drop":
        n = m.get(args.id)
        reason = clean_text(args.reason)
        m.notes.remove(n)
        m.dropped.append(f"- **{n.id}** {today}: {reason} (was: {n.text[:120]})")
        m.save()
        print(f"dropped {n.id}")
        return 0

    if args.cmd == "stats":
        st = [m.status(n) for n in m.notes]
        size = m.path.stat().st_size if m.path.exists() else 0
        print(f"notes {len(m.notes)}  stale {st.count('STALE')}  missing {st.count('MISSING')}  "
              f"sections {len({n.section for n in m.notes})}  bytes {size}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
