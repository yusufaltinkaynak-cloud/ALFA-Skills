# Evaluation task format

Each task lives in `evals/tasks/<split>/<task-id>/`:

```
task.json        metadata and grader configuration
prompt.md        the exact prompt given to the agent (identical in both arms)
workspace/       files copied into the agent's working directory
hidden/          grader-only material; never copied to the agent
```

`split` is `dev` (used while improving skills) or `final` (held out; written
before any experiment and never used to tune skills).

## Rules for prompts
- Describe the job the way a real user would. **Never mention skills, ALFA, or
  any checklist from the skills.**
- End with an explicit output contract, e.g. "End your answer with a fenced
  ```json block of the form {...}". Both arms get the same contract.
- Self-contained: everything needed is in `workspace/`. No network.

## task.json
```json
{ "id": "final-security-2", "skill": "alfa-security", "type": "findings",
  "prompt_file": "prompt.md", "grader": { } }
```

## Types and their hidden material

| type | skill(s) | output contract | hidden/ | score |
|------|----------|-----------------|---------|-------|
| `findings` | auditor, security | ```json {"findings":[{"file","line","description"}]}``` | `ground_truth.json`: `{"line_tolerance":2,"bugs":[{"id","file","lines":[start,end],"desc"}]}` | F1 of seeded defects matched by file + line |
| `tests` | tester | tests written to `workspace/tests/test_*.py` | `reference/<module>` correct code, `mutants/<name>/<module>` realistic buggy variants (6-10) | fraction of mutants killed; 0 if tests fail on the reference |
| `optimize` | optimizer | modified `workspace/<module>` in place | `original/<module>`, `test_correct.py` (pytest, imports `<module>`), `bench.py` with `bench_args()` | 0 if incorrect, else log10(speed-up)/log10(cap) |
| `verdict` | scientist | ```json {"verdict":"supported\|not_supported\|inconclusive","key_factor":"...","effect":"..."}``` | `ground_truth.json`: `{"verdict":..., "key_terms":[...]}` | 0.7·verdict correct + 0.3·key factor named |
| `rubric` | architect, memory, director | free text and/or a deliverable file | `rubric.json`: `{"deliverable_file": optional, "items":[{"id","check"}]}` | fraction of checklist items a blinded judge marks satisfied |

`grader` keys: `tests` → `{"module": "x.py", "support_files": []}`;
`optimize` → `{"module": "x.py", "function": "f", "correctness_test": "test_correct.py", "bench": "bench.py", "speedup_cap": 100}`.

## Seeding defects
- Defects must be realistic (the kind that ships), not syntax errors, and
  unambiguous: a competent reviewer who finds it would agree it is a bug.
- The code around them should be plausible production code with some genuinely
  correct but suspicious-looking parts (to measure false positives).
- Record exact line ranges after the file is final.

## Repair split

`repair` uses `type: functional` with `skill_scope: target`. The task's grader
specifies an `editable` file list and expected test-method count in `checks`.
The prompt asks for working code; no JSON answer format is required. Hidden
`test_checks.py` defines `unittest.TestCase` class `Checks`; `hidden/reference/`
contains a checked solution. The grader runs trusted checks against a fresh
copy of the baseline with only editable submissions overlaid. Protected-file
changes score zero. Subtests are grouped by enclosing method, so no method can
contribute more than one failure. See `docs/PREREG_REPAIR_PILOT.md` for limits.

## Rubric items
Binary, observable in the text ("names at least two alternatives and why each
was rejected"), not taste ("good architecture"). 6-10 items. Include items that
catch traps planted in the task (e.g. a hard constraint that rules out the
popular choice, a decision later reversed in a transcript).

## Short split (round 2)
`evals/tasks/short/<id>/` holds only `task.json` and `prompt.md`. `task.json` has
`"base": "<final task id>"`; workspace and hidden material come from that final task.
The prompt is a short, plain request with no output contract, so the grader reads free
text: `findings` and `verdict` answers go through a blinded judge, `rubric` judges see
every file the agent created or changed. See `docs/PREREG_SHORT_PROMPTS.md`.
