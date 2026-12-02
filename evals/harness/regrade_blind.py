#!/usr/bin/env python3
"""Re-judge the rubric-graded records of a run with blinded text.

Before 2026-12-02 the text sent to the LLM judge was not blinded: workspace paths
contained the arm label and some answers named the skill or its bundled scripts.
This script re-runs only the judge (rubric tasks) on `common.blind`-ed text; the
deterministic graders (findings, tests, optimize, verdict) never saw arm
information and are left unchanged. The earlier score is kept as
`grade.unblinded_score` for transparency.

Usage:
  python evals/harness/regrade_blind.py results/raw/final/<run>.jsonl [--judge-model claude-sonnet-5-5] [--workers 4]
Rewrites results/graded/<split>/<run>.jsonl in place.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import BLIND_VERSION, RESULTS, TASKS, load_task  # noqa: E402
from grade import grade_rubric  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("--judge-model", default="claude-sonnet-5-5")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    random.seed(a.seed)
    raw = Path(a.raw)
    split = raw.parent.name
    graded_path = RESULTS / "graded" / split / raw.name
    answers = {}
    for l in raw.read_text(encoding="utf-8").splitlines():
        if l.strip():
            r = json.loads(l)
            answers[(r["task"], r["agent"], r["arm"], r["rep"])] = r.get("answer", "")
    graded = [json.loads(l) for l in graded_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    # re-judge every rubric record not yet judged with the current blinding version
    # (records whose judge call failed carry no "blinded" mark and are retried)
    todo = [i for i, g in enumerate(graded)
            if g.get("type") == "rubric" and g["grade"].get("blinded") != BLIND_VERSION
            and not g["grade"].get("excluded")]
    random.shuffle(todo)  # judge order carries no arm information
    tasks = {}

    def work(i):
        g = graded[i]
        if g["task"] not in tasks:
            tasks[g["task"]] = load_task(TASKS / split / g["task"])
        ws = Path(g["workspace"]).expanduser()
        new = grade_rubric(tasks[g["task"]], answers[(g["task"], g["agent"], g["arm"], g["rep"])], ws, a.judge_model)
        return i, new

    with cf.ThreadPoolExecutor(a.workers) as ex:
        for i, new in ex.map(work, todo):
            prev = graded[i]["grade"]
            # the score from the original, unblinded grading is kept once and never overwritten
            orig = prev.get("unblinded_score", prev.get("score"))
            hist = prev.get("blind_history", []) + ([{"blinded": prev.get("blinded"), "score": prev.get("score")}]
                                                    if prev.get("blinded") else [])
            graded[i]["grade"] = {**new, "unblinded_score": orig, **({"blind_history": hist} if hist else {})}
            old = prev.get("score")
            print(f"{graded[i]['task']:<22} old={old} new={new.get('score')}", flush=True)
    graded_path.write_text("\n".join(json.dumps(g, ensure_ascii=False) for g in graded) + "\n", encoding="utf-8")
    print(graded_path, f"{len(todo)} re-judged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
