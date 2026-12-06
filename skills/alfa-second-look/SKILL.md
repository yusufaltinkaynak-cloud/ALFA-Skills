---
name: alfa-second-look
description: Before your own finished change, PR, release or report is merged or called done, has an independent agent review it, asking what authors miss (older state present, consumer really reads it, rule collisions) with every finding reproduced. Not for reviewing others' code.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.3.0"
  evaluation: "experimental, not yet measured; built from observed incidents W4-W6 in docs/WEAKNESSES.md (independent audits found most catalogued defects while the author's tests passed)"
---

# ALFA Second Look

In this repository the author's local tests had passed before each audit. Separate review
agents still reported more than 25 findings across three PRs, most of them low severity
(docs/WEAKNESSES.md). That is an observation, not a measured comparison. The author checks what they meant to build; an
independent reviewer checks what was built.

**If you are the reviewer, review the work yourself; do not start another reviewer.**

## When your own work is ready

1. **Start a separate reviewer:** a subagent or another session, never yourself in the same
   context. Give it the diff or the files, the goal in one sentence, and the brief below.
   Tell it not to modify anything.
2. **Fix what it confirms.** Then send the fixes back to the same reviewer for a short
   re-check, which often finds a new small defect.
3. **Report the review honestly:** what was found, what was fixed, and what was left and why.

## Brief for the reviewer

> Review this change for real defects; no style comments. For each finding give file:line,
> severity, a concrete failure scenario, and a reproduction you actually ran or a quote that
> proves it. Answer these three questions explicitly:
> 1. **Existing state.** What happens if an older version, an earlier run, an existing file
>    or a settings file is already present? Is the upgrade or re-run safe?
> 2. **Consumer.** Does the thing that should use this output actually read or run it? This
>    covers the right file, the right path, the right trigger, and the right platform.
> 3. **Collisions.** Does it contradict or overlap an existing rule, instruction, trigger or
>    mandatory step?
> Also check every claim in docs or the PR text against its source. List what you did not
> check.

If no subagent is available, say so and ask the user for a second reviewer instead of
reviewing your own work and calling it independent.
