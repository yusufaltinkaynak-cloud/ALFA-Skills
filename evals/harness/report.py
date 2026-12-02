#!/usr/bin/env python3
"""Summarise graded runs: per skill and agent, control vs skill arm.

Statistics:
  * mean score per arm and the difference (skill - control);
  * 95% bootstrap CI of the difference (resampling runs within each task and arm);
  * permutation p-value (arm labels shuffled within each task);
  * skill trigger rate (share of skill-arm runs where the agent loaded an ALFA skill);
  * cost: tokens, USD (as reported by the CLI), wall time.

Usage: python evals/harness/report.py results/graded/dev/<run>.jsonl [...more files] [--md out.md]
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
from collections import defaultdict
from pathlib import Path


def load(paths):
    recs = []
    for p in paths:
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("grade", {}).get("score") is not None:
                    recs.append(r)
    return recs


def diff(groups):
    """groups: {task: {"control": [scores], "skill": [scores]}} -> mean over tasks of per-task diffs."""
    ds = [statistics.fmean(g["skill"]) - statistics.fmean(g["control"]) for g in groups.values() if g["skill"] and g["control"]]
    return statistics.fmean(ds) if ds else float("nan")


def bootstrap_ci(groups, n=4000, seed=1):
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        g2 = {t: {a: [rng.choice(v) for _ in v] for a, v in g.items()} for t, g in groups.items()}
        vals.append(diff(g2))
    vals.sort()
    return vals[int(0.025 * n)], vals[int(0.975 * n) - 1]


def perm_p(groups, n=4000, seed=2):
    rng = random.Random(seed)
    obs = diff(groups)
    hits = 0
    for _ in range(n):
        g2 = {}
        for t, g in groups.items():
            pool = g["control"] + g["skill"]
            rng.shuffle(pool)
            g2[t] = {"control": pool[: len(g["control"])], "skill": pool[len(g["control"]):]}
        if abs(diff(g2)) >= abs(obs) - 1e-12:
            hits += 1
    return (hits + 1) / (n + 1)


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--md")
    a = ap.parse_args()
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    recs = load(a.files)
    by = defaultdict(lambda: defaultdict(lambda: {"control": [], "skill": []}))
    meta = defaultdict(lambda: defaultdict(list))
    for r in recs:
        key = (r["skill"], r["agent"])
        by[key][r["task"]][r["arm"]].append(r["grade"]["score"])
        meta[key + (r["arm"],)]["tokens"].append((r.get("input_tokens") or 0) + (r.get("output_tokens") or 0))
        meta[key + (r["arm"],)]["cost"].append(r.get("cost_usd"))
        meta[key + (r["arm"],)]["wall"].append(r.get("wall_s"))
        if r["arm"] == "skill":
            meta[key + ("skill",)]["triggered"].append(1 if r.get("skills_used") else 0)

    lines = ["| Skill | Agent | n (ctl/skill) | Control | With skill | Diff | 95% CI | p | Trigger rate | Tokens ctl→skill | Cost $ ctl→skill | Time s ctl→skill |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for key in sorted(by):
        groups = by[key]
        c = [s for g in groups.values() for s in g["control"]]
        s = [x for g in groups.values() for x in g["skill"]]
        if not c or not s:
            continue
        d = diff(groups)
        lo, hi = bootstrap_ci(groups)
        p = perm_p(groups)
        mc, ms = meta[key + ("control",)], meta[key + ("skill",)]
        trig = mean(ms["triggered"])
        fmt = lambda v, f="{:.0f}": "–" if v is None else f.format(v)
        lines.append(
            f"| {key[0]} | {key[1]} | {len(c)}/{len(s)} | {statistics.fmean(c):.2f} | {statistics.fmean(s):.2f} | "
            f"{d:+.2f} | [{lo:+.2f}, {hi:+.2f}] | {p:.3f} | {fmt(trig, '{:.0%}')} | "
            f"{fmt(mean(mc['tokens']))}→{fmt(mean(ms['tokens']))} | {fmt(mean(mc['cost']), '{:.3f}')}→{fmt(mean(ms['cost']), '{:.3f}')} | "
            f"{fmt(mean(mc['wall']))}→{fmt(mean(ms['wall']))} |")
    out = "\n".join(lines)
    print(out)
    if a.md:
        Path(a.md).write_text(out + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
