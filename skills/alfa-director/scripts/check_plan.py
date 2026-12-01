#!/usr/bin/env python3
"""Validate a multi-agent work plan (JSON, see assets/plan-template.json).

Checks: unique ids, unknown dependencies, cycles, inputs produced by some
dependency (or marked external), write collisions between tasks that can run
concurrently, missing definition of done, self-verification.
Standard library only.

Usage: python check_plan.py plan.json
"""
from __future__ import annotations

import json
import os
import sys


def ancestors(tid, deps, memo):
    if tid in memo:
        return memo[tid]
    memo[tid] = set()
    out = set()
    for d in deps.get(tid, []):
        out |= {d} | ancestors(d, deps, memo)
    memo[tid] = out
    return out


def _norm(p) -> str:
    q = os.path.normpath(str(p).replace("\\", "/")).replace("\\", "/")
    return q.lower() if os.name == "nt" or sys.platform == "darwin" else q


def overlapping(wa, wb) -> list:
    """Paths written by both lists; a directory entry ('src/') overlaps every file inside it."""
    out = set()
    for x in wa:
        for y in wb:
            nx, ny = _norm(x), _norm(y)
            if nx == ny or ny.startswith(nx + "/") or nx.startswith(ny + "/"):
                out.add(str(x) if nx == ny else f"{x} ~ {y}")
    return sorted(out)


def check(plan: dict) -> list[str]:
    tasks = plan.get("tasks") or []
    errs = []
    for n, t in enumerate(tasks, 1):
        if not isinstance(t, dict) or not t.get("id"):
            errs.append(f"task #{n} has no id")
    tasks = [t for t in tasks if isinstance(t, dict) and t.get("id")]
    ids = [t["id"] for t in tasks]
    if len(ids) != len(set(ids)):
        errs.append("duplicate task ids")
    by_id = {t["id"]: t for t in tasks}
    deps = {t["id"]: list(t.get("depends_on") or []) for t in by_id.values()}
    for tid, ds in deps.items():
        for d in ds:
            if d not in by_id:
                errs.append(f"{tid}: depends on unknown task {d}")
    if errs:
        return errs  # structural errors make the remaining checks meaningless

    # cycle detection (DFS colouring)
    state = {}

    def visit(n, path):
        if state.get(n) == 1:
            errs.append("cycle: " + " -> ".join(path + [n]))
            return
        if state.get(n) == 2:
            return
        state[n] = 1
        for d in deps.get(n, []):
            if d in by_id:
                visit(d, path + [n])
        state[n] = 2

    for n in by_id:
        visit(n, [])
    if any(e.startswith("cycle") for e in errs):
        return errs

    memo = {}
    anc = {t: ancestors(t, deps, memo) for t in by_id}
    external = set(plan.get("external_inputs", []))
    for tid, t in by_id.items():
        produced = set()
        for a in anc[tid]:
            produced |= set(by_id[a].get("outputs", []))
        for inp in t.get("inputs", []):
            if inp not in produced and inp not in external:
                errs.append(f"{tid}: input '{inp}' is not produced by any dependency (add dependency or list in external_inputs)")
        if not str(t.get("definition_of_done", "")).strip():
            errs.append(f"{tid}: missing definition_of_done")
        if not t.get("verifier"):
            errs.append(f"{tid}: missing verifier")
        elif t.get("verifier") == t.get("owner"):
            errs.append(f"{tid}: owner verifies own work ({t['owner']})")

    ids_sorted = sorted(by_id)
    for i, a in enumerate(ids_sorted):
        for b in ids_sorted[i + 1:]:
            concurrent = a not in anc[b] and b not in anc[a]
            if not concurrent:
                continue
            shared = overlapping(by_id[a].get("writes") or [], by_id[b].get("writes") or [])
            if shared:
                errs.append(f"{a} and {b} can run in parallel but both write {sorted(shared)}")
    if not plan.get("escalations"):
        errs.append("no escalations listed (state 'none' explicitly if there are none)")
    return errs


def main(path: str) -> int:
    errs = check(json.load(open(path, encoding="utf-8")))
    for e in errs:
        print("-", e)
    print("plan OK" if not errs else f"{len(errs)} problem(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
