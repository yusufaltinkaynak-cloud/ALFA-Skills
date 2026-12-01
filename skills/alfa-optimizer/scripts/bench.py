#!/usr/bin/env python3
"""Benchmark and compare two Python implementations of the same function.

Standard library only. Checks that both return equal results on every input,
then reports median wall time and peak memory for each.

Usage:
  python bench.py --old module_old:func --new module_new:func --inputs inputs.py:make_inputs
  python bench.py --old slow.py:solve --repeat 7

`--inputs` names a function returning a list of argument tuples. Without it the
function is called with no arguments. Module paths may be file paths.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import statistics
import sys
import time
import tracemalloc
from pathlib import Path


def load(spec: str):
    path, func = spec.rsplit(":", 1)
    p = Path(path if path.endswith(".py") else path.replace(".", "/") + ".py")
    sys.path.insert(0, str(p.parent.resolve()))
    module_spec = importlib.util.spec_from_file_location(f"_bench_{p.stem}_{id(spec)}", p)
    mod = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(mod)
    return getattr(mod, func)


def measure(fn, inputs, repeat):
    # fresh deep copies for every pass, so in-place functions never see processed data
    results = [fn(*copy.deepcopy(args)) for args in inputs]  # warm-up + reference outputs
    times = []
    for _ in range(repeat):
        batch = copy.deepcopy(inputs)
        t0 = time.perf_counter()
        for args in batch:
            fn(*args)
        times.append(time.perf_counter() - t0)
    batch = copy.deepcopy(inputs)
    tracemalloc.start()
    for args in batch:
        fn(*args)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return results, statistics.median(times), statistics.pstdev(times), peak


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True)
    ap.add_argument("--new")
    ap.add_argument("--inputs")
    ap.add_argument("--repeat", type=int, default=5)
    a = ap.parse_args()
    inputs = load(a.inputs)() if a.inputs else [()]
    r_old, t_old, s_old, m_old = measure(load(a.old), inputs, a.repeat)
    print(f"old: median {t_old*1000:.2f} ms (sd {s_old*1000:.2f}), peak {m_old/1024:.0f} KiB")
    if not a.new:
        return 0
    r_new, t_new, s_new, m_new = measure(load(a.new), inputs, a.repeat)
    print(f"new: median {t_new*1000:.2f} ms (sd {s_new*1000:.2f}), peak {m_new/1024:.0f} KiB")
    same = r_old == r_new
    print(f"outputs identical: {same}")
    if t_new > 0:
        print(f"speed-up: {t_old / t_new:.2f}x")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
