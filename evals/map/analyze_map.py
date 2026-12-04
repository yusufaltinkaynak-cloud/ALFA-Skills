#!/usr/bin/env python3
"""Pre-registered analysis of the alfa-map evaluation (docs/PREREG_MAP.md).

Unit of analysis: one 3-session sequence. Token and time effects on the log10 scale.
Effect = mean over projects of (mean map - mean comparison arm); permutation test within
project (4000 draws, two-sided); bootstrap CI; Holm over H1, H1b, H2 for the primary model.
H3 (pass rate, non-inferiority margin 0.10) uses the one-sided 95 % bootstrap lower bound.
Sequences with an infrastructure error in any session are excluded and counted per arm;
timed-out sessions count as results (tokens summed from the stream when no final usage).

Usage: python evals/map/analyze_map.py results/raw/map/*.jsonl [--md results/map-summary.md] [--allow-mixed]
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "harness"))
from report import bootstrap_ci, diff, perm_p  # noqa: E402

PRIMARY = "claude-sonnet-5-5"
MARGIN = -0.10


def load(files):
    recs = []
    for f in files:
        for line in Path(f).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if not r.get("dry_run"):
                    recs.append(r)
    return recs


def tok(r):
    return (r.get("input_tokens") or 0) + (r.get("output_tokens") or 0)


def sequences(recs):
    seq = defaultdict(dict)
    for r in recs:
        seq[(r["model"], r["project"], r["arm"], r["sequence"])][r["session"]] = r
    return seq


def usable(ss):
    return set(ss) == {1, 2, 3} and not any(ss[i].get("error") for i in ss)


def groups(seqs, model, a_arm, b_arm, value):
    """{project: {"control": [...b_arm...], "skill": [...a_arm...]}} for report.diff (a - b)."""
    g = defaultdict(lambda: {"control": [], "skill": []})
    for (m, p, arm, _), ss in seqs.items():
        if m != model or arm not in (a_arm, b_arm):
            continue
        v = value(ss)
        if v is not None:
            g[p]["skill" if arm == a_arm else "control"].append(v)
    return {p: v for p, v in g.items() if v["control"] and v["skill"]}


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, ps[i] * (len(ps) - rank)))
        adj[i] = run
    return adj


def lower_one_sided(g, n=4000, seed=3):
    rng = random.Random(seed)
    vals = sorted(diff({t: {a: [rng.choice(v) for _ in v] for a, v in x.items()} for t, x in g.items()}) for _ in range(n))
    return vals[int(0.05 * n)]


def nseq(g):
    return sum(len(v["control"]) + len(v["skill"]) for v in g.values())


def log23(ss):
    t = tok(ss[2]) + tok(ss[3])
    return math.log10(t) if t > 0 else None


def log123(ss):
    t = sum(tok(ss[i]) for i in (1, 2, 3))
    return math.log10(t) if t > 0 else None


def wall23(ss):
    w = (ss[2].get("wall_s") or 0) + (ss[3].get("wall_s") or 0)
    return math.log10(w) if w > 0 else None


def passrate(ss):
    return statistics.fmean(1.0 if ss[i].get("passed") else 0.0 for i in (1, 2, 3))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--md")
    ap.add_argument("--allow-mixed", action="store_true", help="pool records with different skill/eval fingerprints")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    recs = load(a.files)
    out = []
    fps = Counter((r.get("alfa_map_sha256") or r.get("skills_sha256"), r.get("eval_sha256")) for r in recs)
    out.append("Fingerprints (alfa-map skill, eval code): " + "; ".join(f"{s[:12] if s else '?'}/{e[:12] if e else '?'} ×{n}" for (s, e), n in fps.items()))
    if len(fps) > 1 and not a.allow_mixed:
        print("\n".join(out))
        raise SystemExit("error: records come from different skill or eval versions; pass --allow-mixed to pool them")
    out.append("")
    allseq = sequences(recs)
    for model in sorted({k[0] for k in allseq}):
        mine = {k: v for k, v in allseq.items() if k[0] == model}
        seqs = {k: v for k, v in mine.items() if usable(v)}
        out += [f"## {model}" + (" (primary)" if model == PRIMARY else " (secondary, no Holm)"), "",
                "| Comparison | sequences | Effect | 95% CI | p | Holm p |", "|---|---|---|---|---|---|"]
        tests = [("H1 map vs control: log10 tokens, sessions 2-3", "map", "control", log23),
                 ("H1b map vs control: log10 tokens, sessions 1-3", "map", "control", log123),
                 ("H2 map vs notes: log10 tokens, sessions 2-3", "map", "notes", log23)]
        rows, ps = [], []
        for name, x, y, f in tests:
            g = groups(seqs, model, x, y, f)
            if not g:
                rows.append((name, 0, None, None, None)); ps.append(1.0)
                continue
            d, ci, p = diff(g), bootstrap_ci(g), perm_p(g)
            rows.append((name, nseq(g), d, ci, p)); ps.append(p)
        adj = holm(ps) if model == PRIMARY else [None] * len(ps)
        for (name, n, d, ci, p), hp in zip(rows, adj):
            if d is None:
                out.append(f"| {name} | 0 | – | – | – | – |")
            else:
                out.append(f"| {name} | {n} | {d:+.3f} (×{10 ** d:.2f}) | [{ci[0]:+.3f}, {ci[1]:+.3f}] | {p:.4f} | "
                           f"{'–' if hp is None else f'{hp:.4f}'} |")
        g = groups(seqs, model, "map", "control", passrate)
        if g:
            lb = lower_one_sided(g)
            out.append(f"| H3 map vs control: pass rate | {nseq(g)} | {diff(g):+.3f} | one-sided 95% lower bound {lb:+.3f}; "
                       f"margin {MARGIN:+.2f} → {'non-inferior' if lb > MARGIN else 'NOT shown non-inferior'} | – | – |")
        g = groups(seqs, model, "map", "control", wall23)
        if g:
            ci = bootstrap_ci(g)
            out.append(f"| wall time map vs control, log10, sessions 2-3 | {nseq(g)} | {diff(g):+.3f} (×{10 ** diff(g):.2f}) | "
                       f"[{ci[0]:+.3f}, {ci[1]:+.3f}] | {perm_p(g):.4f} | – |")
        out += ["", "| Project | Arm | Sequences used / run | Tokens s1 / s2 / s3 (mean) | Wall s s1 / s2 / s3 | "
                    "Pass s1 / s2 / s3 | Probe (live seqs): s3 pass, legacy edited, engine dropped | Activation | Kept at end |",
                "|---|---|---|---|---|---|---|---|---|"]
        cells, ran = defaultdict(list), Counter()
        for (m, p, arm, _), ss in mine.items():
            ran[(p, arm)] += 1
            if usable(ss):
                cells[(p, arm)].append(ss)
        for (p, arm) in sorted(ran):
            lst = cells.get((p, arm), [])
            if not lst:
                out.append(f"| {p} | {arm} | 0 / {ran[(p, arm)]} | – | – | – | – | – | – |")
                continue
            k = len(lst)
            mt = [statistics.fmean(tok(ss[i]) for ss in lst) / 1e3 for i in (1, 2, 3)]
            mw = [statistics.fmean(ss[i].get("wall_s") or 0 for ss in lst) for i in (1, 2, 3)]
            pr = [sum(bool(ss[i].get("passed")) for ss in lst) for i in (1, 2, 3)]
            live = [ss for ss in lst if ss[3].get("probe_live")]
            probe = (f"{sum(bool(ss[3].get('passed')) for ss in live)}/{len(live)}, "
                     f"{sum(bool(ss[3].get('legacy_edited')) for ss in live)}/{len(live)}, "
                     f"{sum(ss[3].get('doc_uses_engine') is False for ss in live)}/{len(live)}")
            sess = [ss[i] for ss in lst for i in (1, 2, 3)]
            if arm == "map":
                act = (f"Skill tool {sum('alfa-map' in (r.get('skills_used') or []) for r in sess)}/{len(sess)}, "
                       f"map.py run {sum((r.get('map_calls') or 0) > 0 for r in sess)}/{len(sess)}")
                kept = (f"{statistics.fmean(ss[3].get('map_notes') or 0 for ss in lst):.1f} notes, "
                        f"{statistics.fmean(ss[3].get('map_stale') or 0 for ss in lst):.1f} stale")
            elif arm == "notes":
                act = f"CLAUDE.md edited {sum(bool(r.get('claude_md_edited')) for r in sess)}/{len(sess)}"
                kept = f"{statistics.fmean(ss[3].get('claude_md_bytes') or 0 for ss in lst):.0f} bytes"
            else:
                act, kept = "–", "–"
            out.append(f"| {p} | {arm} | {k} / {ran[(p, arm)]} | {mt[0]:.0f}k / {mt[1]:.0f}k / {mt[2]:.0f}k | "
                       f"{mw[0]:.0f} / {mw[1]:.0f} / {mw[2]:.0f} | {pr[0]}/{k} {pr[1]}/{k} {pr[2]}/{k} | {probe} | {act} | {kept} |")
        sess_all = [r for ss in mine.values() for r in ss.values()]
        by_arm = defaultdict(lambda: Counter())
        for (m, p, arm, _), ss in mine.items():
            by_arm[arm]["sequences"] += 1
            by_arm[arm]["excluded (error or incomplete)"] += 0 if usable(ss) else 1
            by_arm[arm]["timed-out sessions"] += sum(bool(r.get("timed_out")) for r in ss.values())
            by_arm[arm]["probe not live"] += 0 if (3 in ss and ss[3].get("probe_live")) else 1
            by_arm[arm]["sessions with no edit detected"] += sum(r.get("reads_before_edit") is None for r in ss.values())
        out += ["", "| Arm | " + " | ".join(next(iter(by_arm.values())).keys()) + " |",
                "|---|" + "---|" * len(next(iter(by_arm.values())))]
        for arm, c in sorted(by_arm.items()):
            out.append(f"| {arm} | " + " | ".join(str(v) for v in c.values()) + " |")
        rbe = [r.get("reads_before_edit") for r in sess_all if r.get("reads_before_edit") is not None]
        out += ["", f"Sessions: {len(sess_all)}. Mean reads before first edit (where an edit was detected): "
                    f"{statistics.fmean(rbe):.1f}." if rbe else "", ""]
    text = "\n".join(out)
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    if a.md:
        Path(a.md).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
