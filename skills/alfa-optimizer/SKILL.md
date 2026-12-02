---
name: alfa-optimizer
description: Use this skill whenever code is too slow or uses too much memory, CPU, GPU or disk, or you are asked to speed something up, optimise, profile or benchmark it. Provides a measure-first workflow, a benchmark script that also proves outputs are unchanged, and a playbook of algorithm/data-structure fixes, so optimisations are both large and behaviour-preserving (same results, same order, same signatures).
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.1.0"
  evaluation: "experimental (see docs/EVALUATION.md)"
---

# ALFA Optimizer

No optimisation without a measurement before and after, and no optimisation that
changes results. Guessing where time goes is usually wrong.

## Procedure

1. **Define the target.** Which resource (wall time, CPU, peak RAM, GPU memory,
   disk, network), on which input size, and how much improvement matters.
2. **Lock correctness.** Capture reference outputs for representative inputs
   (or use existing tests) so every change can be checked for identical
   results.
3. **Measure the baseline** with realistic input sizes. Use
   [scripts/bench.py](scripts/bench.py) to time a function repeatedly and
   compare outputs between versions
   (`--old old.py:func --new new.py:func --inputs inputs.py:make_inputs`,
   where `make_inputs()` returns a list of argument tuples). Profile (`python -m cProfile -s cumtime`,
   `tracemalloc`, `py-spy`, `nvidia-smi`, OS disk counters) to see where the
   resource goes.
4. **Fix the biggest cost first**, in this order (see
   [references/playbook.md](references/playbook.md)):
   1. avoid the work (caching, early exit, do it once instead of in a loop),
   2. better algorithm / complexity (O(n^2) -> O(n log n) / O(n)),
   3. better data structure (set/dict lookups instead of list scans),
   4. batch IO and vectorise (fewer syscalls, numpy/pandas, bulk queries),
   5. memory: stream instead of loading everything, smaller dtypes, generators,
   6. parallelism / GPU only after the above.
5. **Verify** identical outputs on all reference inputs, including edge cases
   (empty, duplicates, unsorted, very large).
6. **Report** a table: change, baseline, after, speed-up / saving, how measured
   (input size, repeats, machine).

## Rules

- Keep the public behaviour, function signature and output order unless told
  otherwise. Watch for order changes when replacing lists with sets.
- Report medians of several repeats; note variance.
- Prefer readable fixes with big wins over clever micro-optimisations.
- Do not trade correctness, safety or numerical precision for speed silently;
  if a trade-off exists, state it.
- Say when something is already fast enough and stop.

## Bundled scripts

Scripts live in this skill's own `scripts/` folder (next to this file). Run them with `python <this-skill-folder>/scripts/<name>.py ...` from the project directory; they need only the Python standard library.
