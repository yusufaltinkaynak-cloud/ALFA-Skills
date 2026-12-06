---
name: alfa-portable
description: Catches code that works on one machine and breaks on another (Windows paths and short names, console encoding, CRLF, non-UTF-8 files, python vs python3). Use when code handles file encodings, line endings, paths or subprocesses that must run on Windows and other systems, or CI fails on one OS only.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.3.0"
  evaluation: "experimental, not yet measured; built from observed incidents W1 in docs/WEAKNESSES.md"
---

# ALFA Portable

Agents write for the platform they imagine: POSIX, UTF-8 and LF. In this repository, that
caused seven incidents, all caught before merge (docs/WEAKNESSES.md, W1).

## Rules

- Give every text read or write an explicit encoding. Decide what happens with a BOM, with
  CRLF and with bytes that are not UTF-8. When rewriting a file, keep its line endings and
  never write over a file you could not decode.
- Run Python subprocesses with `sys.executable`, not `python` or `python3`. Give text-mode
  subprocesses an encoding.
- Resolve both sides before comparing paths (`Path.resolve()`). Windows may report a short
  name such as `RUNNER~1` on one side only.
- Text printed to a console may not fit its code page. Use `errors="replace"` for output.
- A test that only runs on your platform proves nothing about the others. Add a CRLF case, a
  non-UTF-8 case and a non-ASCII path case, and run CI on Windows as well.

## Check

Run `python <this-skill-folder>/scripts/portcheck.py <files or folders>` on changed Python
code. Fix each finding or mark the line `# portcheck: ok` with the reason. The script flags
leads, not proven bugs.
