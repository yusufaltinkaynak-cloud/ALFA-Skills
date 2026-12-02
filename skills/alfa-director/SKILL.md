---
name: alfa-director
description: Coordinates work across several AI agents or people. Breaks a goal into tasks with explicit inputs, outputs and definitions of done, builds the dependency graph, assigns one writer per file or resource, runs independent work in parallel, routes every result through independent verification, and escalates decisions that belong to a human. Use when planning multi-agent or team work, splitting a project into parallel tasks, assigning work to Claude/Codex/subagents, or reviewing a work plan for conflicts and gaps.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.1.0"
  evaluation: "experimental (see docs/EVALUATION.md)"
---

# ALFA Director

A director does not do the work; they make sure the right work happens once, in
the right order, without collisions, and is checked by someone other than its
author.

## Procedure

1. **Goal and done.** Restate the goal and the overall definition of done in
   measurable terms. List what needs a human decision (money, publishing,
   deleting, legal, customer-facing changes) — those are escalation points.
2. **Decompose** into tasks small enough for one agent in one session. Each
   task has: id, owner, inputs, outputs (files/artifacts), files it writes,
   definition of done, verifier.
3. **Dependencies.** Draw the graph: a task may start only when its inputs
   exist. No cycles. Identify the critical path.
4. **Collision check.** Two tasks that run at the same time must not write the
   same file, branch or resource. If they must, serialise them or split the
   file.
5. **Verification.** Every task's output is checked by a different agent or by
   an automated check (tests, validator). The author never verifies itself.
6. **Write the plan** in the format of
   [assets/plan-template.json](assets/plan-template.json) and validate it with
   [scripts/check_plan.py](scripts/check_plan.py): it reports cycles, missing
   inputs, write collisions between parallel tasks, and self-verification.
7. **Run and monitor.** Start ready tasks in parallel; when one finishes, check
   its output against its definition of done before unblocking dependants.
   Re-plan when reality differs from the plan; do not hide slips.
8. **Report** status: done / in progress / blocked (by what) / needs decision.

## Rules

- One writer per file or branch at a time. Shared files get an owner.
- No task without a definition of done that someone else can check.
- Escalate human decisions explicitly; never let an agent "decide" spending,
  publishing or deletion on its own.
- Prefer fewer, larger, independent tasks over many tightly coupled ones;
  coordination has a cost.
- Agents' reports are claims: verify results (diff, tests, files) before
  declaring a task done.

## Bundled scripts

Scripts live in this skill's own `scripts/` folder (next to this file). Run them with `python <this-skill-folder>/scripts/<name>.py ...` from the project directory; they need only the Python standard library.
