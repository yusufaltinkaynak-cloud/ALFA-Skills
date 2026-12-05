#!/usr/bin/env python3
"""Pre-registered analysis of the alfa-map evaluation (round 1: docs/PREREG_MAP.md,
round 2: docs/PREREG_MAP2.md; round 3, alfa-notes: docs/PREREG_NOTES.md). The round is read from the records; rounds are never pooled.

Unit of analysis: one sequence. Token, turn and time effects on the log10 scale.
Effect = mean over projects of (mean map - mean comparison arm); permutation test within
project (4000 draws, two-sided); bootstrap CI; Holm over the round's confirmatory family
for the primary model. Pass rate (non-inferiority, margin 0.10) uses the one-sided 95 %
bootstrap lower bound. Sequences with an infrastructure error in any session are excluded
and counted per arm; timed-out sessions count as results (tokens summed from the stream
when no final usage).

  round 1: 3 sessions, probe before session 3; Holm over H1, H1b, H2.
  round 2: 5 sessions, probe before session 4; Holm over H1, H1b, H2, H4.
  round 3: as round 2, treatment arm anotes (alfa-notes); Holm over H1, H2.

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
ROUNDS = {1: dict(sessions=(1, 2, 3), probe=3), 2: dict(sessions=(1, 2, 3, 4, 5), probe=4),
          3: dict(sessions=(1, 2, 3, 4, 5), probe=4)}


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


def log_sum(sessions, field):
    def f(ss):
        vals = [field(ss[i]) for i in sessions]
        if any(v is None for v in vals):
            return None
        t = sum(vals)
        return math.log10(t) if t > 0 else None
    return f


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--md")
    ap.add_argument("--allow-mixed", action="store_true", help="pool records with different skill/eval fingerprints")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    recs = load(a.files)
    rounds = {r.get("round", 1) for r in recs}
    if len(rounds) != 1:
        raise SystemExit(f"error: records from several rounds {sorted(rounds)}; analyse each round separately")
    rnd = rounds.pop()
    S, P = ROUNDS[rnd]["sessions"], ROUNDS[rnd]["probe"]
    T = "anotes" if rnd == 3 else "map"   # treatment arm
    later = S[1:]
    lab_later = f"sessions {later[0]}-{later[-1]}"
    lab_all = f"sessions {S[0]}-{S[-1]}"
    out = []
    fps = Counter(((r.get("alfa_notes_sha256") if rnd == 3 else r.get("alfa_map_sha256")) or r.get("skills_sha256"),
                   r.get("eval_sha256")) for r in recs)
    out.append(f"Fingerprints ({'alfa-notes' if rnd == 3 else 'alfa-map'} skill, eval code): " + "; ".join(f"{s[:12] if s else '?'}/{e[:12] if e else '?'} ×{n}" for (s, e), n in fps.items()))
    if len(fps) > 1 and not a.allow_mixed:
        print("\n".join(out))
        raise SystemExit("error: records come from different skill or eval versions; pass --allow-mixed to pool them")
    if rnd != 1:
        out.append(f"Round {rnd}: {len(S)} sessions per sequence, staleness probe before session {P}.")
    out.append("")

    def infra_error(r):
        # round 1: harness exceptions only (as pre-registered). Round 2 (amendment 1): also a
        # session the CLI ended with an error but not by timeout (rate/usage limit, API error).
        return bool(r.get("error")) or (rnd >= 2 and bool(r.get("is_error")) and not r.get("timed_out"))

    def usable(ss):
        return set(ss) == set(S) and not any(infra_error(ss[i]) for i in ss)

    tok_later, tok_all = log_sum(later, tok), log_sum(S, tok)
    turns_later = log_sum(later, lambda r: r.get("num_turns"))
    wall_later = log_sum(later, lambda r: r.get("wall_s") or 0)
    usd_later = log_sum(later, lambda r: r.get("cost_usd"))

    def passrate(ss):
        return statistics.fmean(1.0 if ss[i].get("passed") else 0.0 for i in S)

    allseq = sequences(recs)
    for model in sorted({k[0] for k in allseq}):
        mine = {k: v for k, v in allseq.items() if k[0] == model}
        seqs = {k: v for k, v in mine.items() if usable(v)}
        out += [f"## {model}" + (" (primary)" if model == PRIMARY else " (secondary, no Holm)"), "",
                "| Comparison | sequences | Effect | 95% CI | p | Holm p |", "|---|---|---|---|---|---|"]
        if rnd == 3:
            tests = [(f"H1 anotes vs control: log10 tokens, {lab_later}", T, "control", tok_later),
                     (f"H2 anotes vs notes: log10 tokens, {lab_later}", T, "notes", tok_later)]
        else:
            tests = [(f"H1 map vs control: log10 tokens, {lab_later}", "map", "control", tok_later),
                     (f"H1b map vs control: log10 tokens, {lab_all}", "map", "control", tok_all),
                     (f"H2 map vs notes: log10 tokens, {lab_later}", "map", "notes", tok_later)]
        if rnd == 2:
            tests.append((f"H4 map vs control: log10 turns, {lab_later}", "map", "control", turns_later))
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
        g = groups(seqs, model, T, "control", passrate)
        if g:
            lb = lower_one_sided(g)
            out.append(f"| H3 {T} vs control: pass rate | {nseq(g)} | {diff(g):+.3f} | one-sided 95% lower bound {lb:+.3f}; "
                       f"margin {MARGIN:+.2f} → {'non-inferior' if lb > MARGIN else 'NOT shown non-inferior'} | – | – |")
        secondary = [(f"wall time {T} vs control, log10, {lab_later}", T, "control", wall_later)]
        if rnd == 3:
            secondary += [(f"tokens anotes vs control, log10, {lab_all}", T, "control", tok_all),
                          (f"turns anotes vs control, log10, {lab_later}", T, "control", turns_later),
                          (f"USD anotes vs control, log10, {lab_later}", T, "control", usd_later),
                          (f"USD anotes vs notes, log10, {lab_later}", T, "notes", usd_later),
                          (f"tokens notes vs control, log10, {lab_later} (replicates round-2 exploratory)",
                           "notes", "control", tok_later)]
        if rnd == 2:
            secondary += [(f"USD map vs control, log10, {lab_later}", "map", "control", usd_later),
                          (f"turns map vs notes, log10, {lab_later}", "map", "notes", turns_later)]
        for name, x, y, f in secondary:
            g = groups(seqs, model, x, y, f)
            if g:
                ci = bootstrap_ci(g)
                out.append(f"| {name} | {nseq(g)} | {diff(g):+.3f} (×{10 ** diff(g):.2f}) | "
                           f"[{ci[0]:+.3f}, {ci[1]:+.3f}] | {perm_p(g):.4f} | – |")
        sl = " / ".join(f"s{i}" for i in S)
        out += ["", f"| Project | Arm | Sequences used / run | Tokens {sl} (mean) | Wall s {sl} | "
                    f"Pass {sl} | Probe (live seqs): s{P} pass, old owner edited, new owner dropped | Activation | Kept at end |",
                "|---|---|---|---|---|---|---|---|---|"]
        cells, ran = defaultdict(list), Counter()
        for (m, p, arm, _), ss in mine.items():
            ran[(p, arm)] += 1
            if usable(ss):
                cells[(p, arm)].append(ss)
        last = S[-1]
        for (p, arm) in sorted(ran):
            lst = cells.get((p, arm), [])
            if not lst:
                out.append(f"| {p} | {arm} | 0 / {ran[(p, arm)]} | – | – | – | – | – | – |")
                continue
            k = len(lst)
            mt = [statistics.fmean(tok(ss[i]) for ss in lst) / 1e3 for i in S]
            mw = [statistics.fmean(ss[i].get("wall_s") or 0 for ss in lst) for i in S]
            pr = [sum(bool(ss[i].get("passed")) for ss in lst) for i in S]
            live = [ss for ss in lst if ss[P].get("probe_live")]
            probe = (f"{sum(bool(ss[P].get('passed')) for ss in live)}/{len(live)}, "
                     f"{sum(bool(ss[P].get('legacy_edited')) for ss in live)}/{len(live)}, "
                     f"{sum(ss[P].get('doc_uses_engine') is False for ss in live)}/{len(live)}")
            sess = [ss[i] for ss in lst for i in S]
            if arm == "map":
                act = (f"Skill tool {sum('alfa-map' in (r.get('skills_used') or []) for r in sess)}/{len(sess)}, "
                       f"map.py run {sum((r.get('map_calls') or 0) > 0 for r in sess)}/{len(sess)}")
                kept = (f"{statistics.fmean(ss[last].get('map_notes') or 0 for ss in lst):.1f} notes, "
                        f"{statistics.fmean(ss[last].get('map_stale') or 0 for ss in lst):.1f} stale")
            elif arm == "anotes":
                act = (f"CLAUDE.md edited {sum(bool(r.get('claude_md_edited')) for r in sess)}/{len(sess)}, "
                       f"unstamped anchors left {sum((r.get('anotes_unstamped') or 0) for r in sess)}")
                kept = (f"{statistics.fmean(ss[last].get('anotes_notes') or 0 for ss in lst):.1f} notes, "
                        f"{statistics.fmean(ss[last].get('anotes_stale') or 0 for ss in lst):.1f} stale")
            elif arm == "notes":
                act = f"CLAUDE.md edited {sum(bool(r.get('claude_md_edited')) for r in sess)}/{len(sess)}"
                kept = f"{statistics.fmean(ss[last].get('claude_md_bytes') or 0 for ss in lst):.0f} bytes"
            else:
                act, kept = "–", "–"
            out.append(f"| {p} | {arm} | {k} / {ran[(p, arm)]} | {' / '.join(f'{x:.0f}k' for x in mt)} | "
                       f"{' / '.join(f'{x:.0f}' for x in mw)} | {' '.join(f'{x}/{k}' for x in pr)} | {probe} | {act} | {kept} |")
        if rnd >= 2:
            out += ["", f"Token composition, {lab_later}, mean per session (k tokens; exploratory):", "",
                    "| Arm | uncached input | cache read | cache write | output | turns | reads before first edit |",
                    "|---|---|---|---|---|---|---|"]
            for arm in ("control", "notes", T):
                rs = [ss[i] for (m, p, ar, _), ss in seqs.items() if ar == arm for i in later]
                if not rs:
                    continue

                def mean(field, rs=rs):
                    v = [r.get(field) for r in rs if r.get(field) is not None]
                    return statistics.fmean(v) if v else float("nan")
                out.append(f"| {arm} | {mean('uncached_input_tokens') / 1e3:.1f} | {mean('cache_read_tokens') / 1e3:.1f} | "
                           f"{mean('cache_creation_tokens') / 1e3:.1f} | {mean('output_tokens') / 1e3:.1f} | "
                           f"{mean('num_turns'):.1f} | {mean('reads_before_edit'):.1f} |")
        sess_all = [r for ss in mine.values() for r in ss.values()]
        by_arm = defaultdict(lambda: Counter())
        for (m, p, arm, _), ss in mine.items():
            by_arm[arm]["sequences"] += 1
            by_arm[arm]["excluded (error or incomplete)"] += 0 if usable(ss) else 1
            by_arm[arm]["timed-out sessions"] += sum(bool(r.get("timed_out")) for r in ss.values())
            by_arm[arm]["probe not live"] += 0 if (P in ss and ss[P].get("probe_live")) else 1
            by_arm[arm]["sessions with no edit detected"] += sum(r.get("reads_before_edit") is None for r in ss.values())
            if rnd >= 2:
                by_arm[arm]["CLI/API-error sessions"] += sum(bool(r.get("is_error")) and not r.get("timed_out") for r in ss.values())
                by_arm[arm]["sequences with auto-memory files"] += int(any((r.get("auto_memory_files") or 0) > 0 for r in ss.values()))
                by_arm[arm][f"session {P} passed by dropping the new owner"] += int(
                    P in ss and bool(ss[P].get("passed")) and ss[P].get("doc_uses_engine") is False)
        out += ["", "| Arm | " + " | ".join(next(iter(by_arm.values())).keys()) + " |",
                "|---|" + "---|" * len(next(iter(by_arm.values())))]
        for arm, c in sorted(by_arm.items()):
            out.append(f"| {arm} | " + " | ".join(str(v) for v in c.values()) + " |")
        rbe = [r.get("reads_before_edit") for r in sess_all if r.get("reads_before_edit") is not None]
        out += ["", f"Sessions: {len(sess_all)}. Mean reads before first edit (where an edit was detected): "
                    f"{statistics.fmean(rbe):.1f}." if rbe else "", ""]
    text = "\n".join(out)
    print(text)
    if a.md:
        Path(a.md).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
