#!/usr/bin/env python3
"""Pre-registered analysis of the short-prompt round (docs/PREREG_SHORT_PROMPTS.md).

Usage:
  python evals/harness/analyze_short.py --short results/graded/short/*.jsonl \
      --long results/graded/final/*.jsonl [--md results/short-summary.md]
"""
from __future__ import annotations

import argparse
import random
import statistics
from collections import defaultdict

from report import bootstrap_ci, diff, load, perm_p

WEAK = 0.5


def groups_by(recs, agent, model=None, skill=None, strip=None):
    g = defaultdict(lambda: {"control": [], "skill": []})
    for r in recs:
        if r["agent"] != agent or (model and r.get("model") != model) or (skill and r["skill"] != skill):
            continue
        task = r["task"].replace(strip, "", 1) if strip else r["task"]
        g[task][r["arm"]].append(r["grade"]["score"])
    return {t: v for t, v in g.items() if v["control"] and v["skill"]}


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def interaction_ci(short, long, n=4000, seed=3):
    rng = random.Random(seed)
    common = sorted(set(short) & set(long))
    s, l = {t: short[t] for t in common}, {t: long[t] for t in common}
    res = lambda gs: {t: {a: [rng.choice(v) for _ in v] for a, v in g.items()} for t, g in gs.items()}
    vals = sorted(diff(res(s)) - diff(res(l)) for _ in range(n))
    return diff(s) - diff(l), vals[int(0.025 * n)], vals[int(0.975 * n) - 1], len(common)


def consistency(groups):
    weak = {a: [x < WEAK for g in groups.values() for x in g[a]] for a in ("control", "skill")}
    worst = {a: statistics.fmean(min(g[a]) for g in groups.values()) for a in ("control", "skill")}
    sd = {a: statistics.fmean(statistics.pstdev(g[a]) for g in groups.values()) for a in ("control", "skill")}
    return {a: (sum(weak[a]), len(weak[a]), worst[a], sd[a]) for a in ("control", "skill")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--short", nargs="+", required=True)
    ap.add_argument("--long", nargs="*", default=[])
    ap.add_argument("--md")
    a = ap.parse_args()
    short, long = load(a.short), load(a.long)
    out = []
    agents = sorted({(r["agent"], r.get("model")) for r in short})
    for agent, model in agents:
        g = groups_by(short, agent, model)
        if not g:
            continue
        d, (lo, hi), p = diff(g), bootstrap_ci(g), perm_p(g)
        n = sum(len(v["control"]) + len(v["skill"]) for v in g.values())
        out += [f"## {agent} / {model}", "",
                f"**Pooled effect (16 tasks, n={n} runs):** {d:+.3f}  95% CI [{lo:+.3f}, {hi:+.3f}]  p={p:.4f}", ""]
        c = consistency(g)
        out += ["| Arm | Weak runs (<0.5) | Mean worst run per task | Mean within-task SD |", "|---|---|---|---|"]
        for arm in ("control", "skill"):
            w, tot, worst, sd = c[arm]
            out.append(f"| {arm} | {w}/{tot} ({w / tot:.0%}) | {worst:.3f} | {sd:.3f} |")
        out.append("")
        lg = groups_by(long, agent, model, strip="final-")
        sg = {t.replace("short-", "", 1): v for t, v in g.items()}
        if lg:
            dd, ilo, ihi, k = interaction_ci(sg, lg)
            out += [f"**Short minus long (H3), {k} tasks:** effect short {diff({t: sg[t] for t in lg if t in sg}):+.3f}, "
                    f"long {diff({t: lg[t] for t in sg if t in lg}):+.3f}, difference {dd:+.3f}  95% CI [{ilo:+.3f}, {ihi:+.3f}]", ""]
        rows, ps = [], []
        for skill in sorted({r["skill"] for r in short}):
            gs = groups_by(short, agent, model, skill)
            if not gs:
                continue
            ctl = statistics.fmean(x for v in gs.values() for x in v["control"])
            sk = statistics.fmean(x for v in gs.values() for x in v["skill"])
            ps.append(perm_p(gs))
            rows.append([skill, ctl, sk, diff(gs), *bootstrap_ci(gs), ps[-1]])
        adj = holm(ps)
        out += ["| Skill | Control | With skill | Diff | 95% CI | p | Holm p |", "|---|---|---|---|---|---|---|"]
        for row, pa in zip(rows, adj):
            s, ctl, sk, dv, l2, h2, pv = row
            out.append(f"| {s} | {ctl:.2f} | {sk:.2f} | {dv:+.2f} | [{l2:+.2f}, {h2:+.2f}] | {pv:.3f} | {pa:.3f} |")
        out.append("")
        tok = defaultdict(lambda: defaultdict(list))
        for r in short:
            if r["agent"] == agent and r.get("model") == model:
                tok[r["arm"]]["tokens"].append((r.get("input_tokens") or 0) + (r.get("output_tokens") or 0))
                tok[r["arm"]]["wall"].append(r.get("wall_s") or 0)
                if r.get("cost_usd") is not None:
                    tok[r["arm"]]["cost"].append(r["cost_usd"])
        f = lambda arm, k: statistics.fmean(tok[arm][k]) if tok[arm][k] else float("nan")
        out += [f"Cost per run, control → skill: tokens {f('control', 'tokens'):,.0f} → {f('skill', 'tokens'):,.0f}; "
                f"USD {f('control', 'cost'):.3f} → {f('skill', 'cost'):.3f}; wall s {f('control', 'wall'):.0f} → {f('skill', 'wall'):.0f}", ""]
    text = "\n".join(out)
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    if a.md:
        from pathlib import Path
        Path(a.md).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
