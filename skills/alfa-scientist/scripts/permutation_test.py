#!/usr/bin/env python3
"""Permutation / circular-shift null test for a difference between two groups.

Standard library only.

Usage examples:
  # difference in mean of 'outcome' between group values A and B (labels shuffled)
  python permutation_test.py data.csv --value outcome --group arm --a A --b B

  # same, but shuffle labels only within each level of 'site' (stratified)
  python permutation_test.py data.csv --value outcome --group arm --a A --b B --strata site

  # correlation between two aligned columns, null = circular shift of one column
  python permutation_test.py series.csv --x col1 --y col2 --circular

Prints the observed statistic, the null distribution summary and a two-sided p-value.
"""
from __future__ import annotations

import argparse
import csv
import math
import random
import statistics
from collections import defaultdict


def num(s: str) -> float:
    v = float(s)
    if not math.isfinite(v):
        raise SystemExit(f"non-finite value {s!r} in data; clean or drop it first")
    return v


def mean_diff(values, labels, a, b):
    va = [v for v, l in zip(values, labels) if l == a]
    vb = [v for v, l in zip(values, labels) if l == b]
    if not va or not vb:
        raise SystemExit("a group is empty")
    return statistics.fmean(va) - statistics.fmean(vb)


def corr(x, y):
    mx, my = statistics.fmean(x), statistics.fmean(y)
    sxy = sum((i - mx) * (j - my) for i, j in zip(x, y))
    sxx = sum((i - mx) ** 2 for i in x)
    syy = sum((j - my) ** 2 for j in y)
    return sxy / (sxx * syy) ** 0.5 if sxx and syy else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--value"); ap.add_argument("--group"); ap.add_argument("--a"); ap.add_argument("--b")
    ap.add_argument("--strata")
    ap.add_argument("--x"); ap.add_argument("--y"); ap.add_argument("--circular", action="store_true")
    ap.add_argument("-n", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    rows = list(csv.DictReader(open(args.csv, newline="", encoding="utf-8")))

    if args.x and args.y:
        x = [num(r[args.x]) for r in rows]
        y = [num(r[args.y]) for r in rows]
        obs = corr(x, y)
        null = []
        for _ in range(args.n):
            if args.circular:
                k = rng.randrange(1, len(y))
                ys = y[k:] + y[:k]
            else:
                ys = y[:]
                rng.shuffle(ys)
            null.append(corr(x, ys))
        label = "correlation"
    else:
        values = [num(r[args.value]) for r in rows]
        labels = [r[args.group] for r in rows]
        obs = mean_diff(values, labels, args.a, args.b)
        groups = defaultdict(list)
        for i, r in enumerate(rows):
            groups[r[args.strata] if args.strata else "_all"].append(i)
        null = []
        for _ in range(args.n):
            perm = labels[:]
            for idx in groups.values():
                sub = [labels[i] for i in idx]
                rng.shuffle(sub)
                for i, l in zip(idx, sub):
                    perm[i] = l
            null.append(mean_diff(values, perm, args.a, args.b))
        label = f"mean({args.a}) - mean({args.b})"

    tol = 1e-12 * max(1.0, abs(obs))  # permutations reproducing the observed split count as extreme
    p = (1 + sum(abs(v) >= abs(obs) - tol for v in null)) / (1 + len(null))
    print(f"statistic: {label}")
    print(f"observed: {obs:.6g}")
    print(f"null: mean={statistics.fmean(null):.4g} sd={statistics.pstdev(null):.4g} n={len(null)}")
    print(f"two-sided p = {p:.4g}")


if __name__ == "__main__":
    main()
