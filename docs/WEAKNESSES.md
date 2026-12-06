# Agent weakness catalog (2026-12-06)

The measured rounds suggest why most skills showed no benefit. They asked the model to
follow long procedures for work it already did well (all mutants caught in both arms, all
hidden tests passed). A skill should instead close a gap the model actually has.

This catalog lists gaps observed while building this repository. Each one was a real
mistake by a coding agent (Claude, working in this repo), found by an independent audit
agent, by CI or by the CEO.

**Limits.** These are observations, not measured rates:
- one agent and one repository;
- the counts are of incidents, not of opportunities;
- the source column names where each was found.

Whether a baseline agent makes these mistakes often enough for a skill to help is the
question the next evaluation must answer ([REDESIGN.md](REDESIGN.md)).

| # | Weakness | Incidents (where found) | Why the model misses it |
|---|---|---|---|
| W1 | **Platform and encoding edge cases**: Windows paths, short names (`RUNNER~1`), console encoding, CRLF, non-UTF-8 files, `python` vs `python3` | 7: PR #11 audit (stdin encoding, CRLF rewrite, non-UTF-8 corruption, `python` not on PATH), PR #11 CI (8.3 short path), PR #12 audit (stderr encoding), a shell heredoc turning `\n` into a line break while building PR #11 (seen in the session, not in the history) | It writes for the platform it imagines (POSIX, UTF-8) and tests there |
| W2 | **Claims stronger than the evidence**: status labels without the rule that grants them, unmeasured causes stated as fact, selective citation of rounds | 9: PR #2 audit (non-blind judge, "Codex loaded every skill" from substring match), PR #11 audit (unmeasured "upkeep" cause, "no extra cost"), PR #12 audit ("supported" without a pre-registered rule, round 1 left out), PR #13 audit ("only measured saving", "each skill", 40 % without its scope) | It summarises toward a clean story; nothing checks each sentence against its source |
| W3 | **Personal data leaking into outputs**: home paths in records, truncated paths that escape a redaction pattern | 3: PR #3 (double-escaped and Git Bash paths), PR #5 (truncated `/c/Users/<name>` cut short after clipping), commit history | Redaction is written for the path form it expects and run after truncation |
| W4 | **Upgrade and existing-state paths**: what happens to files from an earlier version, a re-run, or a settings file already present | 4: PR #11 audit (unsafe `settings.json` merge, missing end marker), PR #13 audit (opt-in skills left stale after upgrade), PR #12 audit (re-run after `CLAUDE.md` appears) | It designs for a clean install |
| W5 | **Writing to a place the consumer never reads**: the right content in a file the tool ignores | 2: PR #12 audit (`AGENTS.md` that Claude Code does not load), PR #7 pilot (skill never triggered, 0/3) | It checks that the file was written, not that it is used |
| W6 | **Collisions between instructions**: two skills triggering on the same request, a new rule contradicting a mandatory step | 2: PR #12 audit (alfa-map vs alfa-plain-notes trigger), PR #13 audit ("do only the steps that change the result" vs mutation testing) | Each text is reviewed alone |
| W7 | **Tests that follow the implementation, not the requirement**: a pin test that compares against a file that can change together with the code, unchecked return codes | 3: PR #12 audit (pin test followed the harness file, return code unchecked), PR #11 (a wrong expectation in the first test) | Tests are written after the code, from the code |
| W8 | **Destructive shortcuts in the working tree**: reverting files to undo one change and losing others | 1: this session (`git checkout --` dropped uncommitted README and CHANGELOG edits; caught and re-applied) | Speed; the command's scope was wider than the intent |

## What stood out

- **An independent second look found most of these.** The PR bodies of #11–#13 count more
  than 25 audit findings, most of them low severity. The authoring agent's local tests had
  passed before each audit; CI caught one more defect (the Windows short path). About 6 of the
  incidents above came from CI, a pilot, the history or the CEO rather than from an audit.
  This is an observation, not a measured comparison.
- **W1, W2, W3 and W7 are mechanical enough to check with a script.** W4, W5 and W6 need a
  question asked at the right moment ("what if an older version is already installed?",
  "does the consumer actually read this file?").
- **None of these needs a long procedure.** Each needs one rule at the point of failure, or
  one check.
