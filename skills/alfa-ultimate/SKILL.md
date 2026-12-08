---
name: alfa-ultimate
description: "End-to-end discipline for any task that changes code, config or docs. Read the project's rules and nearby code first, find unstated requirements (other callers, older data, platform, where output goes), change in small tested steps, and verify every claim before saying done."
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.3.0"
  evaluation: "experimental; measured on Gemini (docs/ULTIMATE_RESULTS.md), benefit not shown (ceiling on primary tasks, secondary p = 0.25); built from the incidents in docs/WEAKNESSES.md and the misses read by hand in docs/IMPLICIT_PILOT_RESULTS.md and docs/IMPLICIT_MAIN_RESULTS.md"
---

# ALFA Ultimate

Most mistakes by capable agents do not come from missing knowledge. They come from stopping too
early: editing a file without reading the project around it, or saying "done" without checking.
In this repository's evaluations, the misses were requirements that were in a project document or
in a second code path, not in the request. Most reporting errors were numbers or claims that
nobody re-checked (docs/WEAKNESSES.md).

Follow the six steps in order. For a small change they take a minute or two. **Never skip
steps 3 and 5.**

## 1. Understand

- Restate the goal in one sentence and list each explicit requirement.
- If something is ambiguous, pick the most conservative reading. Say so in the final report;
  ask only if a wrong guess would be costly.

## 2. Read before you write

- From the project root, run `python <this-skill-folder>/scripts/scan.py`. It lists:
  - the project's documents and the rule-like lines in them (must, never, always, do not);
  - line-ending and encoding settings, CI platforms, released versions;
  - existing helper functions for privacy, config, migration and escaping.
- Read every document whose rules touch what you are changing: logs, data formats, privacy,
  releases, platforms.
- Open the file you change, the code that calls it and the code it calls. Search for the name
  of the function or setting you are changing.

## 3. Find the requirements nobody wrote down

Ask these five questions about your change and write down every answer that adds a requirement:

1. **Who else uses this?** Other callers, background jobs, a second code path with its own
   default, and whatever reads the file you write.
2. **What already exists?** Files or settings written by an earlier version, stored records
   without the new field, an existing user's data. They must still load and keep their values.
3. **Where does it run?** Windows as well as Linux. Open text with `encoding="utf-8"`, use
   `newline=""` for CSV, write LF for shell scripts, quote paths, and use `sys.executable`
   rather than `python`.
4. **Where does the output go?** If a log, report, record or published file can be seen by
   anyone else, keep out home paths, user names, e-mail addresses and secrets. This covers
   exception messages and tracebacks too. Use the project's own helper if it has one.
5. **What does the project already do?** Reuse its helpers, patterns, logger and file layout.
   Do not invent a parallel one.

## 4. Change in small, tested steps

- Make the smallest change that meets the requirements from steps 1 and 3. Follow the existing
  style. Leave unrelated code alone.
- Test each requirement, including those from step 3: old data, the other caller, non-ASCII
  text, a Windows path. Add a test file if the project has none.
- Run the tests and read the output. A command that failed or printed an error has not done its
  job, whatever you expected it to do.

## 5. Verify before you say done

- Re-read the request and step 3's list. For each requirement, point to the evidence: a test
  name, a command and its output, or a line in the diff.
- Read your whole diff once, as a reviewer would. Look for debug output left in, files you did
  not mean to change, and broken existing behaviour.
- Every number and factual claim you will report: recompute it, or quote it from its source.
  If you did not check something, say "not checked". Do not guess.

## 6. Report

- What changed, file by file.
- What was verified, and how.
- What was not verified, and any assumption or decision the user should know about.

## Bundled files

- [scripts/scan.py](scripts/scan.py): `scan.py [root]`. Uses only the Python standard library,
  reads files only, and prints at most 120 lines.
