---
name: alfa-redact
description: Stops personal data (home paths with user names, e-mail addresses, real names) from reaching commits, logs, records or published files, in common path forms, escaped or truncated. Use before committing, publishing or sharing files, and when writing code that records paths, logs or tool output.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.3.0"
  evaluation: "experimental; measured once on one task (docs/IMPLICIT_MAIN_RESULTS.md), benefit not shown; built from observed incidents W3 in docs/WEAKNESSES.md"
---

# ALFA Redact

Redaction written for one path form misses the others. In this repository, home paths
leaked into records in a double-escaped form, a Git Bash form and a truncated form
(docs/WEAKNESSES.md, W3). Once pushed, a leak stays in the history.

## Rules

- **Redact before you truncate or clip.** A cut name no longer matches a pattern written
  for the full one.
- **Cover every form of the same path:** `C:\Users\x`, `C:/Users/x`, JSON-escaped
  `C:\\Users\\x`, Git Bash `/c/Users/x`, WSL `/mnt/c/Users/x`, `/home/x` and `/Users/x`.
- **Keep e-mail addresses and real names out of records and published text,** unless the
  user asked for them, as in a LICENSE.
- **A leak found after a commit is not fixed by a new commit.** Tell the user it is still
  in the history.

## Check

Before committing or publishing, run
`python <this-skill-folder>/scripts/leakscan.py --staged --name <user name>` (or pass files
or folders). It exits with 2 when nothing was scanned, for example before `git add`. Fix
every finding or confirm with the user that it is meant to be public. The script knows
common path forms only; read what you publish as well.
