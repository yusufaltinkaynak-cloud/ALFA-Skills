#!/usr/bin/env python3
"""Pre-registered analysis of round 3 (docs/PREREG_ROUND3.md): deliverable quality without
score caps, plus cost.

Usage: python evals/harness/analyze_r3.py results/graded/r3/*.jsonl [--md results/r3-summary.md]
"""
from __future__ import annotations

import argparse
import statistics
import sys
from collections import defaultdict
from pathlib import Path

from report import bootstrap_ci, diff, load, perm_p

METRIC = {"optimize": "log_speedup", "tests": "kill_rate"}


def groups(recs, model, typ, tasks=None, field=None):
    g = defaultdict(lambda: {"control": [], "skill": []})
    for r in recs:
        if r.get("model") != model or r["type"] != typ or (tasks and r["task"] not in tasks):
            continue
        v = r["grade"].get(field or METRIC[typ])
        if v is None and typ == "optimize":
            v = 0.0  # a result that could not be timed counts as no speed-up
        if v is not None:
            g[r["task"]][r["arm"]].append(v)
    return {t: v for t, v in g.items() if v["control"] and v["skill"]}


def line(name, g):
    d, (lo, hi), p = diff(g), bootstrap_ci(g), perm_p(g)
    n = sum(len(v["control"]) + len(v["skill"]) for v in g.values())
    return f"| {name} | {n} | {d:+.3f} | [{lo:+.3f}, {hi:+.3f}] | {p:.4f} |"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--md")
    a = ap.parse_args()
    recs = load(a.files)
    out = []
    for model in sorted({r.get("model") for r in recs}):
        out += [f"## {model}", "", "| Comparison | runs | Effect (skill − control) | 95% CI | p |", "|---|---|---|---|---|"]
        out.append(line("H1 optimizer, log10 speed-up, 4 tasks", groups(recs, model, "optimize")))
        out.append(line("… new tasks only (optimize-3, -4)", groups(recs, model, "optimize", {"r3-optimize-3", "r3-optimize-4"})))
        out.append(line("H2 tester, mutant kill rate, 2 tasks", groups(recs, model, "tests")))
        out.append(line("tester, number of test functions", groups(recs, model, "tests", field="n_tests")))
        out += ["", "| Task | Arm | Metric per run | Mean tokens | Mean wall s | Mean metric per 100k tokens |", "|---|---|---|---|---|---|"]
        by = defaultdict(list)
        for r in recs:
            if r.get("model") == model:
                by[(r["task"], r["arm"])].append(r)
        for (task, arm), rs in sorted(by.items()):
            typ = rs[0]["type"]
            vals = [r["grade"].get(METRIC[typ]) or 0.0 for r in rs]
            shown = [r["grade"].get("speedup") for r in rs] if typ == "optimize" else vals
            tok = [(r.get("input_tokens") or 0) + (r.get("output_tokens") or 0) for r in rs]
            eff = statistics.fmean(v / (t / 1e5) for v, t in zip(vals, tok) if t)
            fmt = ", ".join("–" if s is None else (f"{s:.0f}x" if typ == "optimize" else f"{s:.2f}") for s in shown)
            out.append(f"| {task} | {arm} | {fmt} | {statistics.fmean(tok):,.0f} | "
                       f"{statistics.fmean(r.get('wall_s') or 0 for r in rs):.0f} | {eff:.3f} |")
        trig = [bool(r.get("skills_used")) for r in recs if r.get("model") == model and r["arm"] == "skill"]
        out += ["", f"Skill loaded in {sum(trig)}/{len(trig)} skill-arm runs.", ""]
    text = "\n".join(out)
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    if a.md:
        Path(a.md).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
