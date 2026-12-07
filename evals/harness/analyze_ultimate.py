#!/usr/bin/env python3
"""Analysis fixed in docs/PREREG_ULTIMATE.md (written before the runs).

Usage: python evals/harness/analyze_ultimate.py results/graded/<split>/<run>.jsonl [more graded files...]

Gemini runs: agent antigravity, model GEMINI, arms control / skill (alfa-ultimate only).
Opus runs:   agent antigravity, model OPUS, arm control (reference only, not in the test).
Records with any other model are listed and left out. All included records must share one
repo_commit and one skills_sha256, and no (run, task, model, arm, rep) may appear twice;
otherwise the script stops with exit code 2.
"""
from __future__ import annotations

import itertools
import json
import random
import statistics as st
import sys
from collections import defaultdict

GEMINI = "gemini-4-neon-high"
OPUS = "claude-opus-5-5-high"
SKILL = "alfa-ultimate"
PRIMARY_PREFIX = "repair-"  # least contaminated subset: the skill was written after seeing gap and imp
EXACT_MAX = 20


def invalid_reason(r: dict) -> str | None:
    g = r.get("grade") or {}
    if r.get("harness_error") or r.get("excluded") or g.get("score") is None:
        return "not graded"
    if any(k in g for k in ("grader_failure", "protected_changes", "missing")):
        return "grader"
    if r.get("is_error") and not r.get("timed_out"):
        return "agent error"  # e.g. quota ran out mid-run; a timeout is the agent's and counts
    if r.get("arm") == "control" and (r.get("skills_used") or r.get("outside_access")):
        return "control touched a skill or another workspace"
    return None


def failed_names(r: dict) -> list[str]:
    g = r.get("grade") or {}
    return [x.split(".")[-1] for x in g.get("failures", []) + g.get("errors", [])]


def sign_flip_p(diffs: list[float], n_perm: int = 100_000, seed: int = 7) -> float:
    """One-sided paired sign-flip test of mean(diffs) > 0; exact for n <= EXACT_MAX."""
    obs = sum(diffs)
    n = len(diffs)
    if n <= EXACT_MAX:
        hits = total = 0
        for f in itertools.product((1, -1), repeat=n):
            total += 1
            hits += sum(d * s for d, s in zip(diffs, f)) >= obs - 1e-12
        return hits / total
    rng = random.Random(seed)
    vals = [sum(d * rng.choice((1, -1)) for d in diffs) for _ in range(n_perm)]
    return sum(v >= obs - 1e-12 for v in vals) / len(vals)


def test(name: str, tasks: list[str], gem) -> None:
    if not tasks:
        print(f"{name}: no tasks with both arms valid -> NOT SHOWN")
        return
    diffs = [st.mean(gem[t]["skill"]) - st.mean(gem[t]["control"]) for t in tasks]
    mc = st.mean(st.mean(gem[t]["control"]) for t in tasks)
    ms = st.mean(st.mean(gem[t]["skill"]) for t in tasks)
    p = sign_flip_p(diffs)
    verdict = "SUPPORTED" if (ms > mc and p < 0.05) else "NOT SHOWN"
    print(f"{name}: mean score control {mc:.3f} -> skill {ms:.3f}, diff {ms - mc:+.3f}, "
          f"one-sided sign-flip p = {p:.4f} over {len(tasks)} tasks -> {verdict}")


def main(paths: list[str]) -> int:
    recs = [json.loads(line) for p in paths for line in open(p, encoding="utf-8") if line.strip()]
    recs = [r for r in recs if r.get("agent") == "antigravity"]
    seen, other = set(), []
    for r in recs:
        key = (r.get("run_id"), r.get("task"), r.get("model"), r.get("arm"), r.get("rep"))
        if key in seen:
            print(f"STOP: duplicate record {key}")
            return 2
        seen.add(key)
    keep = []
    for r in recs:
        m = r.get("model")
        if m == GEMINI and r.get("arm") in ("control", "skill") and r.get("skill_override") == SKILL:
            keep.append(r)
        elif m == OPUS and r.get("arm") == "control":
            keep.append(r)
        else:
            other.append((r.get("task"), m, r.get("arm")))
    for field in ("repo_commit", "skills_sha256"):
        vals = {r.get(field) for r in keep}
        if len(vals) != 1:
            print(f"STOP: {field} differs between records: {sorted(map(str, vals))}")
            return 2
    print(f"records: {len(keep)} used, {len(other)} left out (other model/arm): {other}")
    gem, opus, invalid = defaultdict(lambda: defaultdict(list)), defaultdict(list), []
    extra = defaultdict(lambda: defaultdict(list))
    for r in keep:
        why = invalid_reason(r)
        if why:
            invalid.append((r.get("task"), r.get("model"), r.get("arm"), r.get("rep"), why))
            continue
        s = r["grade"]["score"]
        if r["model"] == OPUS:
            opus[r["task"]].append(s)
            continue
        gem[r["task"]][r["arm"]].append(s)
        e = extra[r["arm"]]
        e["implicit_fail"].append(any(n.startswith("test_implicit_") for n in failed_names(r)))
        e["tokens"].append((r.get("input_tokens") or 0) + (r.get("output_tokens") or 0)
                           + (r.get("thinking_tokens") or 0))
        e["cache"].append(r.get("cache_read_tokens") or 0)
        e["wall"].append(r.get("wall_s") or 0)
        if r["arm"] == "skill":
            e["used"].append(bool(r.get("skills_used")))
    # a task enters when each arm has at least one valid run; its score is the mean of its valid runs
    tasks = sorted(t for t in gem if gem[t]["control"] and gem[t]["skill"])
    print(f"Gemini tasks with both arms valid: {len(tasks)}; invalid runs: {len(invalid)} {invalid}")
    print("\n| task | control | skill | diff | opus |\n|---|---|---|---|---|")
    for t in tasks:
        d = st.mean(gem[t]["skill"]) - st.mean(gem[t]["control"])
        o = f"{st.mean(opus[t]):.2f}" if opus.get(t) else "-"
        print(f"| {t} | {st.mean(gem[t]['control']):.2f} | {st.mean(gem[t]['skill']):.2f} | {d:+.2f} | {o} |")
    print()
    test("PRIMARY (repair tasks)", [t for t in tasks if t.startswith(PRIMARY_PREFIX)], gem)
    test("secondary (all tasks)", tasks, gem)
    for sub in ("gap-", "imp-"):
        ts = [t for t in tasks if t.startswith(sub)]
        if ts:
            d = st.mean(st.mean(gem[t]["skill"]) - st.mean(gem[t]["control"]) for t in ts)
            print(f"subset {sub}* (descriptive): {len(ts)} tasks, mean diff {d:+.3f}")
    ot = [t for t in tasks if opus.get(t)]
    if ot:
        mo = st.mean(st.mean(opus[t]) for t in ot)
        mc = st.mean(st.mean(gem[t]["control"]) for t in ot)
        ms = st.mean(st.mean(gem[t]["skill"]) for t in ot)
        gap = mo - mc
        print(f"gap closure (descriptive, {len(ot)} tasks): opus {mo:.3f}, gemini {mc:.3f}, "
              f"gemini+skill {ms:.3f}; " + (f"gap {gap:+.3f}; share closed {(ms - mc) / gap:.0%}"
                                            if gap > 0 else "no gap"))
    for arm in ("control", "skill"):
        e = extra[arm]
        if not e["wall"]:
            continue
        line = (f"{arm}: runs with an implicit-check failure {sum(e['implicit_fail'])}/{len(e['implicit_fail'])}, "
                f"mean tokens in+out+thinking {st.mean(e['tokens']):,.0f} (cache read {st.mean(e['cache']):,.0f} "
                f"not included), median wall {st.median(e['wall']):.0f}s")
        if arm == "skill":
            line += f", skill read {sum(e['used'])}/{len(e['used'])}"
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
