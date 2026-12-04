# Evaluation fixtures

Code under `tasks/*/*/workspace/` is **intentionally defective or insecure**. It is input for review experiments and must never be deployed or imported by other code.

## Working-code repair pilot

Read `docs/PREREG_REPAIR_PILOT.md` before rerunning: model calls consume the
connected CLI subscription quota. The following commands start a new experiment;
they do not recreate the historical model responses.

```bash
python evals/harness/run.py --split repair --agents claude --model claude-sonnet-5-5 --reps 1 --workers 2 --timeout 300
python evals/harness/run.py --split repair --agents claude --model claude-haiku-5-5 --reps 1 --workers 2 --timeout 300
python evals/harness/grade.py results/raw/repair/<run-id>.jsonl
python evals/harness/report_repair.py results/graded/repair/<sonnet-run>.jsonl results/graded/repair/<haiku-run>.jsonl --md results/repair-summary.md
```

Raw records retain `submission` source and task/skill hashes. Grading uses the
original run workspaces; to inspect an archived submission on another machine,
copy the corresponding task's `workspace/` to a temporary directory, overlay
the recorded `submission` files, and call `functional.grade_functional` with
`common.load_task(...)`. Preserve any recorded protected-file failure when
replaying: restoring the baseline SPEC is not evidence that the agent kept it.

The report deliberately omits significance tests for this one-repetition pilot.
