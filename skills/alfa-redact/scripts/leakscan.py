#!/usr/bin/env python3
"""Find personal data before it is committed or published.

Looks for:
  home   home-directory paths in common forms (Windows forms in any case): C:\\Users\\<name>,
         C:/Users/<name>, JSON-escaped, URL-encoded, UNC \\\\host\\c$\\Users\\<name>, Git Bash
         /c/Users/<name>, WSL /mnt/c/Users/<name>, /home/<name>, /var/home/<name>, macOS
         /Users/<name>, ~<name>; truncated names are caught too (a cut name is still a name)
  email  e-mail addresses (GitHub noreply, noreply@anthropic.com and example.* are allowed)
  name   any extra string given with --name (case-insensitive), e.g. a user or real name

Usage:
  leakscan.py [PATH ...] [--name TEXT ...] [--staged]
    PATH      files or folders to scan (folders recursively, .git skipped)
    --staged  scan the staged content as the commit will get it, read from the git index
              (default when no PATH is given)
Silence one line with "leakscan: ok" in it. Exit 1 if anything is found, 2 on a usage error
or when no text file was scanned (for example --staged with nothing staged).
Python standard library only.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

SEP = r"(?:\\{1,4}|/|%5C|%2F)"
NAME = r"([^\\/\s\"'<>|:*?`()\[\]{},;%]+)"
# Windows paths are case-insensitive, and tools often print them lower-cased, so the drive,
# UNC, URL-encoded, Git Bash and WSL forms ignore case. POSIX /home and macOS /Users are
# case-sensitive on purpose: "/users/42" or "/Home/Index" are web routes, not home folders.
HOME_WIN = re.compile(
    r"(?:(?:\b[A-Za-z]:|%3A|\\\\[^\\/\s]+\\[A-Za-z]\$)" + SEP + r"(?:Users|Documents and Settings)" + SEP
    + r"|(?<![\w.])/(?:mnt/)?[a-zA-Z]/Users/)" + NAME,
    re.I,
)
HOME_POSIX = re.compile(r"(?:(?<![\w.])/(?:var/)?home/|(?<![\w./])/Users/)" + NAME)
TILDE = re.compile(r"(?<![\w/~])~([a-z][a-z0-9._-]+)(?=[/\\])", re.I)
PLACEHOLDERS = {"user", "username", "<user>", "you", "me", "name", "runner", "runneradmin",
                "public", "default", "all", "shared", "...", "x", "$user", "%username%",
                "{user}", "<you>", "<name>", "example"}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ALLOWED_EMAIL = re.compile(r"(@users\.noreply\.github\.com|^noreply@anthropic\.com|@example\.(com|org|net))$", re.I)


def staged_blobs() -> list[tuple[str, bytes]]:
    """(path, content) of each staged file, read from the index: that is what the commit gets,
    even when the working-tree copy was edited (or a finding fixed) without staging again."""
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True)
        if top.returncode != 0:
            raise RuntimeError("not a git repository")
        root = top.stdout.decode("utf-8", errors="replace").strip()
        r = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"],
                           capture_output=True, cwd=root)
        if r.returncode != 0:
            raise RuntimeError("not a git repository")
        out = []
        for p in (x for x in r.stdout.split(b"\0") if x):
            name = p.decode("utf-8", errors="replace")
            blob = subprocess.run(["git", "cat-file", "blob", f":{name}"], capture_output=True, cwd=root)
            if blob.returncode != 0:
                raise RuntimeError(f"cannot read staged {name}")
            out.append((name, blob.stdout))
        return out
    except OSError:
        raise RuntimeError("git is missing") from None


def iter_files(paths: list[Path]):
    for p in paths:
        if p.is_dir():
            yield from sorted(x for x in p.rglob("*") if x.is_file() and ".git" not in x.parts)
        elif p.is_file():
            yield p


def scan_text(text: str, names: list[str]) -> list[tuple[int, str, str]]:
    out = []
    lowered_names = [n.lower() for n in names if n]
    for i, line in enumerate(text.splitlines(), 1):
        if "leakscan: ok" in line:
            continue
        for m in [*HOME_WIN.finditer(line), *HOME_POSIX.finditer(line)]:
            who = m.group(1).strip().lower()
            if who and who not in PLACEHOLDERS and not who.startswith(("$", "%", "<", "{")):
                out.append((i, "home", m.group(0)))
        for m in TILDE.finditer(line):
            if m.group(1).lower() not in PLACEHOLDERS:
                out.append((i, "home", m.group(0)))
        for m in EMAIL.finditer(line):
            if not ALLOWED_EMAIL.search(m.group(0)):
                out.append((i, "email", m.group(0)))
        low = line.lower()
        for n in lowered_names:
            if n in low:
                out.append((i, "name", n))
    return out


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    names: list[str] = []
    paths: list[Path] = []
    staged = False
    it = iter(argv)
    for a in it:
        if a == "--name":
            v = next(it, None)
            if not v:
                print("--name needs a value", file=sys.stderr)
                return 2
            names.append(v)
        elif a == "--staged":
            staged = True
        else:
            paths.append(Path(a))
    missing = [p for p in paths if not p.exists()]
    if missing:
        print(f"not found: {missing[0]}", file=sys.stderr)
        return 2
    items = ((str(f), f.read_bytes()) for f in iter_files(paths))
    try:
        if staged or not paths:
            items = [*items, *staged_blobs()]
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 2
    found = scanned = 0
    for f, data in items:
        if b"\0" in data[:4096]:
            continue  # binary
        scanned += 1
        for line, kind, match in scan_text(data.decode("utf-8", errors="replace"), names):
            print(f"{f}:{line}: {kind}: {match}")
            found += 1
    if not scanned:
        # A silent pass on nothing would look like "clean" (e.g. --staged before git add).
        print("no text files scanned; stage the files first or pass paths", file=sys.stderr)
        return 2
    print(f"{found} finding(s) in {scanned} file(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
