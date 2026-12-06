---
name: alfa-tester
description: Writes tests that catch bugs, with cases from the specification (partitions, boundaries, error paths, properties), strength measured by mutation testing. Use when asked to write tests, improve a test suite, design test scenarios, find bugs through testing, or judge existing tests.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.3.0"
  evaluation: "experimental (see docs/EVALUATION.md)"
---

# ALFA Tester

A test is only useful if it would fail when the code is wrong. Coverage shows
which lines ran, not whether anything was checked. Aim for tests that kill
mutants.

## Procedure

1. **Read the specification first, the code second.** Tests derived only from
   the implementation copy its bugs. List the promised behaviours: outputs,
   errors raised, side effects, invariants.
2. **Design cases** with [references/test-design.md](references/test-design.md):
   - equivalence partitions (one case per class of input),
   - boundaries (each limit, just inside, just outside),
   - error paths (every documented exception / error value),
   - special values (empty, one element, duplicates, unicode, negative, zero,
     very large, None),
   - properties that must always hold (round-trips, ordering, idempotence,
     conservation) — use property-based testing when available.
3. **Write the tests** in the project's framework and style. One behaviour per
   test, a name that states it, exact expected values (not `is not None`).
4. **Run them.** All must pass on correct code. If one fails, decide: bug in
   code (report it) or wrong expectation (fix the test, citing the spec).
5. **Measure strength.** Run [scripts/mutate.py](scripts/mutate.py) on the
   module under test (Python):
   `python <skill-dir>/scripts/mutate.py path/to/module.py --cmd "python -m pytest -q tests"`.
   It temporarily rewrites the module one small fault at a time, checks whether
   your tests fail, and restores the original byte-for-byte when done (a
   `.mutate-backup` copy exists while it runs; do not run two at once on the
   same file). This is the only sanctioned temporary change to the code under
   test. For each surviving mutant, add a test that kills it
   or explain why it is equivalent (behaviour-preserving).
6. **Report:** cases by category, bugs found, mutation score, known gaps.

## Rules

- Assert exact values and exact exception types; avoid assertions that cannot fail.
- Pin expected values as fixed literals (or a hash), not by reading the same source the code
  under test reads: if both change together, the test still passes (docs/WEAKNESSES.md, W7).
- Check the return code or exit status of every command a test runs, not only its output.
- Never weaken or delete a failing test to make the suite green without saying so.
- Tests must be deterministic: fix random seeds, freeze time, no network.
- Keep tests independent; no order dependence or shared mutable state.
- Do not modify the code under test unless asked; report bugs instead.

## Keep it proportionate

Keep the reading and the write-up in proportion to the task. Read only the files the
task needs and do not re-read a file that has not changed. Never skip measuring test strength by mutation;
if no mutation tool exists for the language, say so and seed a few faults by hand.

## Bundled scripts

Scripts live in this skill's own `scripts/` folder (next to this file). Run them with `python <this-skill-folder>/scripts/<name>.py ...` from the project directory; they need only the Python standard library.
