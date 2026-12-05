---
name: alfa-debugger
description: Reproduce a reported failure, separate competing causes, fix it, and verify against the original symptom and nearby behavior. Use for crashes, wrong output, intermittent failures or regressions.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.2.0"
  evaluation: "experimental; see docs/EVALUATION_REPAIR.md"
---

# ALFA Debugger

Find the cause that explains the observation, then make the smallest complete
correction. A disappearing symptom alone does not establish the cause.

## Diagnose

- Capture the failing input, expected behavior, actual behavior, and relevant
  environment. Run the existing reproducer before editing when possible. If it
  cannot be reproduced, distinguish observed evidence from the user's report.
- Trace the failing value or state transition back to its origin. Check callers,
  lifecycle, ownership and exceptional paths as well as the line that fails.
  For stateful failures, reproduce the sequence, not just its last operation.
- When several explanations fit, choose a small experiment that distinguishes
  them. Record its prediction before running it. Avoid changing several causes
  at once; a speculative refactor makes the explanation harder to test.
- Check the scope of state: request, user, tenant, process, retry or transaction.
  A key or guard that is correct in one scope may be wrong in another. Inspect
  aliases and mutation when the result depends on call order.

## Correct and verify

- Preserve the documented contract, including error behavior. Do not turn an
  exception into a success value, disable a check, or weaken a test to hide the
  failure. If the contract is contradictory, explain the conflict.
- Add a regression check that fails on the original implementation and passes
  with the correction. Exercise a nearby valid case and the relevant boundary
  or failure path, particularly after partial work or a retry.
- Run the applicable existing tests. If the environment blocks verification,
  report the exact limitation; do not describe an unrun check as passing.

Conclude with the reproduced symptom, the causal mechanism, the correction,
and the checks actually run. Keep any remaining hypothesis separate from the
verified explanation.

## Keep it proportionate

Keep the reading and the write-up in proportion to the task. Read only the files the
task needs and do not re-read a file that has not changed. Never skip trying to reproduce the failure
(or saying why it could not be reproduced) and verifying the fix against it.
