#!/usr/bin/env python3
"""Short project notes in CLAUDE.md, checked for staleness by script, not by the model.

The notes live in one marked block of the agent instruction file (CLAUDE.md, or AGENTS.md
when only that exists). The agent loads that file at the start of every session anyway, so
reading the notes needs no tool call. Each note is one line ending with the files it rests
on:

    - VAT is computed in billing/legacy.py, not core.py. [billing/legacy.py@1a2b3c4d]

The agent writes `[billing/legacy.py]`; this script adds the content hash (`stamp`). When a
file changes, notes resting on it are stale. Hooks report stale notes to the agent at the
moment they matter (session start, right after editing the file), so the agent never has to
run a check itself and nothing is printed while all notes hold.

Commands (relative paths are taken from the project root: --root, CLAUDE_PROJECT_DIR or cwd):
  init                 add the empty notes block to CLAUDE.md (or AGENTS.md)
  stamp                add hashes to anchors that have none
  check [--files P ..] list stale or missing notes; exit 1 if any
  hook                 Claude Code hook entry point (SessionStart / PostToolUse); never fails
  setup                init, stamp, and add both hooks to .claude/settings.json

Python standard library only. The script never calls a model.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import posixpath
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

START = "<!-- alfa-notes:start -->"
END = "<!-- alfa-notes:end -->"
BLOCK = f"""{START}
## Project notes
Facts that cost effort to learn in this project. When you learn one, add a line: a trap, \
the file that really owns a behaviour, the command that actually works, or "change X, also \
change Y". Not what the code or README already says. One fact per line, ending with the \
files it rests on: `- fact [path/a.py, path/b.py]`. Hashes are added by script. A note \
reported stale: check it, fix the text and write its files again without hashes, or delete it.
{END}
"""
NOTE_RE = re.compile(r"^(\s*-\s+.*?\S)\s+\[([^\[\]]+)\]\s*$")
ANCHOR_RE = re.compile(r"^(.+?)(?:@([0-9a-f]{8}))?$")
MAX_LISTED = 8


@dataclass
class Anchor:
    path: str
    hash: str | None


@dataclass
class Note:
    lineno: int        # index into the file's lines
    text: str
    anchors: list[Anchor]
    cr: str = ""       # "\r" when the original line ended in CRLF

    def line(self) -> str:
        return f"{self.text} [{', '.join(a.path + (f'@{a.hash}' if a.hash else '') for a in self.anchors)}]" + self.cr


def file_hash(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]


def project_root(arg: str | None) -> Path:
    return Path(arg or os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()


class NotesError(SystemExit):
    pass


def read_doc(path: Path) -> str | None:
    """File text, or None if it is not valid UTF-8 (then nothing is ever written back)."""
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return None


def notes_file(root: Path) -> Path:
    """The instruction file holding the block; CLAUDE.md unless only AGENTS.md exists."""
    for name in ("CLAUDE.md", "AGENTS.md"):
        p = root / name
        if p.exists() and START in (read_doc(p) or ""):
            return p
    if not (root / "CLAUDE.md").exists() and (root / "AGENTS.md").exists():
        return root / "AGENTS.md"
    return root / "CLAUDE.md"


def resolve(root: Path, rel: str) -> Path | None:
    """Path inside the project, or None if it points outside."""
    root = root.resolve()      # Windows short names (RUNNER~1) must match the resolved long form
    p = (root / rel).resolve()
    return p if p == root or root in p.parents else None


def same(a: Path, b: Path) -> bool:
    return os.path.normcase(str(a)) == os.path.normcase(str(b))


@dataclass
class Doc:
    lines: list[str]          # split on "\n" only; a CRLF line keeps its "\r"
    notes: list[Note]
    untracked: int = 0        # "- " lines in the block that are not valid notes
    broken: bool = False      # start marker without an end marker
    writable: bool = True


def read_notes(path: Path) -> Doc:
    if not path.exists():
        return Doc([], [])
    text = read_doc(path)
    writable = text is not None
    if text is None:
        text = path.read_bytes().decode("utf-8", errors="replace")
    lines = text.split("\n")
    plain = [ln[:-1] if ln.endswith("\r") else ln for ln in lines]
    starts = [i for i, ln in enumerate(plain) if ln.strip() == START]
    if not starts:
        return Doc(lines, [], writable=writable)
    lo = starts[0]
    ends = [i for i, ln in enumerate(plain) if ln.strip() == END and i > lo]
    if not ends:
        return Doc(lines, [], broken=True, writable=writable)
    notes, untracked = [], 0
    for i in range(lo + 1, ends[0]):
        ln = plain[i]
        m = NOTE_RE.match(ln)
        anchors = []
        if m:
            for part in m.group(2).split(","):
                part = part.strip().strip("`").strip()
                if not part:
                    continue
                am = ANCHOR_RE.match(part)
                rel = posixpath.normpath(am.group(1).replace("\\", "/"))
                anchors.append(Anchor(rel, am.group(2)))
        if anchors:
            notes.append(Note(i, m.group(1), anchors, "\r" if lines[i].endswith("\r") else ""))
        elif ln.lstrip().startswith("- "):
            untracked += 1
    return Doc(lines, notes, untracked, writable=writable)


def write_lines(path: Path, lines: list[str]) -> None:
    path.write_bytes("\n".join(lines).encode("utf-8"))


def status(root: Path, note: Note) -> list[tuple[str, str]]:
    """(path, problem) for each anchor that no longer holds: 'stale', 'missing' or 'outside'."""
    bad = []
    for a in note.anchors:
        p = resolve(root, a.path)
        if p is None:
            bad.append((a.path, "outside"))
        elif not p.is_file():
            bad.append((a.path, "missing"))
        elif a.hash and file_hash(p) != a.hash:
            bad.append((a.path, "stale"))
    return bad


def cmd_init(root: Path) -> int:
    path = notes_file(root)
    raw = path.read_bytes() if path.exists() else b""
    text = read_doc(path) if path.exists() else ""
    if text is None:
        raise NotesError(f"{path.name} is not valid UTF-8; add the notes block by hand")
    if START in text:
        print(f"notes block already in {path.name}")
        return 0
    nl = "\r\n" if b"\r\n" in raw else "\n"
    block = BLOCK.replace("\n", nl)
    sep = "" if not text or text.endswith(nl * 2) else (nl if text.endswith(nl) or text.endswith("\n") else nl * 2)
    path.write_bytes((text + sep + block).encode("utf-8"))
    print(f"added notes block to {path.name}")
    return 0


def stamp(root: Path) -> int:
    """Add hashes to anchors without one. Returns how many anchors were stamped."""
    path = notes_file(root)
    doc = read_notes(path)
    if not doc.writable or doc.broken:
        return 0
    lines, n = doc.lines, 0
    for note in doc.notes:
        changed = False
        for a in note.anchors:
            p = resolve(root, a.path)
            if a.hash is None and p is not None and p.is_file():
                a.hash, changed = file_hash(p), True
                n += 1
        if changed:
            lines[note.lineno] = note.line()
    if n:
        write_lines(path, lines)
    return n


def problems(root: Path, files: list[str] | None = None) -> list[tuple[Note, list[tuple[str, str]]]]:
    notes = read_notes(notes_file(root)).notes
    wanted = None
    if files:
        wanted = []
        for f in files:
            p = Path(f)
            wanted.append((p if p.is_absolute() else root / p).resolve())
    out = []
    for note in notes:
        if wanted is not None:
            targets = [resolve(root, a.path) for a in note.anchors]
            if not any(t is not None and same(t, w) for t in targets for w in wanted):
                continue
        bad = status(root, note)
        if bad:
            out.append((note, bad))
    return out


def describe(found) -> list[str]:
    rows = []
    for note, bad in found:
        why = ", ".join(f"{p} {k}" for p, k in bad)
        rows.append(f"{note.text.strip().removeprefix('-').strip()}  ({why})")
    return rows


def cmd_check(root: Path, files: list[str] | None) -> int:
    doc = read_notes(notes_file(root))
    if doc.broken:
        print(f"notes block has no end marker ({END}); fix it, nothing is checked or stamped until then")
        return 1
    if doc.untracked:
        print(f"{doc.untracked} line(s) in the notes block are not tracked: a note must end with [file, ...]")
    if not doc.writable:
        print("notes file is not valid UTF-8; hashes will not be added")
    found = problems(root, files)
    for row in describe(found):
        print(row)
    if not found:
        print("all notes hold")
    return 1 if found else 0


def hook(root: Path, event: dict) -> str:
    """Return the hook's stdout (empty when there is nothing to say)."""
    name = event.get("hook_event_name") or "PostToolUse"
    nfile = notes_file(root)
    if not nfile.exists() or START not in (read_doc(nfile) or ""):
        return ""
    stamp(root)
    if name == "SessionStart":
        found = problems(root)
        lead = "alfa-notes: these project notes rest on files that changed since they were written. Check one before relying on it, then fix or delete it:"
    elif name == "PostToolUse":
        path = (event.get("tool_input") or {}).get("file_path")
        if not path:
            return ""
        p = Path(path)
        if not p.is_absolute():
            p = Path(event.get("cwd") or root) / p
        p = p.resolve()
        if same(p, nfile.resolve()):
            return ""
        found = problems(root, [str(p)])
        # remind once per note and file version in a session, not after every edit
        seen_file = Path(tempfile.gettempdir()) / f"alfa-notes-{re.sub(r'[^A-Za-z0-9_-]', '', str(event.get('session_id') or 'x'))[:64]}.json"
        try:
            seen = set(json.loads(seen_file.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            seen = set()
        fresh = []
        for note, bad in found:
            key = note.text.strip() + "|" + "|".join(f"{a}:{file_hash(resolve(root, a)) if k == 'stale' else k}" for a, k in bad)
            if key not in seen:
                seen.add(key)
                fresh.append((note, bad))
        found = fresh
        if found:
            try:
                seen_file.write_text(json.dumps(sorted(seen)), encoding="utf-8")
            except OSError:
                pass
        lead = "alfa-notes: you changed a file these project notes rest on. If a note is no longer true, fix or delete it before finishing:"
    else:
        return ""
    if not found:
        return ""
    rows = describe(found)
    shown = rows[:MAX_LISTED] + ([f"... and {len(rows) - MAX_LISTED} more (notes.py check)"] if len(rows) > MAX_LISTED else [])
    msg = lead + "\n" + "\n".join("- " + r for r in shown)
    return json.dumps({"hookSpecificOutput": {"hookEventName": name, "additionalContext": msg}})


def cmd_hook(root_arg: str | None) -> int:
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        if not isinstance(event, dict):
            return 0
        root = project_root(root_arg or os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd"))
        out = hook(root, event)
        if out:
            print(out)
    except BaseException:  # noqa: BLE001 - a hook must never break the agent's session
        return 0
    return 0


def cmd_setup(root: Path) -> int:
    settings = root / ".claude" / "settings.json"
    data: dict = {}
    if settings.exists():
        try:
            data = json.loads(settings.read_bytes().decode("utf-8-sig"))
        except ValueError:
            data = None
        if not isinstance(data, dict) or not isinstance(data.get("hooks", {}), dict) or any(
                not isinstance(data.get("hooks", {}).get(e, []), list) for e in ("SessionStart", "PostToolUse")):
            raise NotesError(f"{settings} is not in the expected form; nothing changed. Fix it or add the hooks by hand "
                             "(see the hook commands in notes.py setup).")
    script = Path(__file__).resolve()
    try:
        target = f'"$CLAUDE_PROJECT_DIR/{script.relative_to(root).as_posix()}"'
    except ValueError:
        target = f'"{script.as_posix()}"'
    # python3 first (Linux/macOS), then python (Windows); a missing interpreter must not fail the hook
    command = f"python3 {target} hook 2>/dev/null || python {target} hook 2>/dev/null || true"
    cmd_init(root)
    stamp(root)
    hooks = data.setdefault("hooks", {})
    for event, matcher in (("SessionStart", None), ("PostToolUse", "Edit|Write|MultiEdit")):
        groups = hooks.setdefault(event, [])
        if any(isinstance(g, dict) and isinstance(h, dict) and "scripts/notes.py" in str(h.get("command", "")).replace("\\", "/")
               for g in groups for h in (g.get("hooks") or [] if isinstance(g, dict) else [])):
            continue
        group = {"hooks": [{"type": "command", "command": command}]}
        if matcher:
            group = {"matcher": matcher, **group}
        groups.append(group)
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"hooks written to {settings.relative_to(root).as_posix()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["hook"] or argv[2:3] == ["hook"] and argv[:1] == ["--root"]:          # the hook must never fail, not even on bad arguments
        i = argv.index("--root") if "--root" in argv else -1
        return cmd_hook(argv[i + 1] if 0 <= i < len(argv) - 1 else None)
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("init", "stamp", "check", "setup"):
        sp = sub.add_parser(name)
        sp.add_argument("--root", dest="sub_root")
        if name == "check":
            sp.add_argument("--files", nargs="*")
    a = ap.parse_args(argv)
    root = project_root(a.sub_root or a.root)
    if a.cmd == "init":
        return cmd_init(root)
    if a.cmd == "stamp":
        print(f"stamped {stamp(root)} anchor(s)")
        return 0
    if a.cmd == "check":
        return cmd_check(root, a.files)
    return cmd_setup(root)


if __name__ == "__main__":
    raise SystemExit(main())
