#!/usr/bin/env python3
"""Grade raw run records. Graders never see which arm produced an output.

Each record is reduced to (task, answer text, workspace path) before grading;
arm/agent labels are re-attached only after scoring. Rubric tasks are judged by
a separate model call that receives an anonymised output in random order.

Usage:
  python evals/harness/grade.py results/raw/dev/<run>.jsonl [--judge-model claude-sonnet-5-5]
Writes results/graded/<split>/<run>.jsonl
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import importlib.util
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import BLIND_VERSION, RESULTS, TASKS, blind, last_json_block, load_task  # noqa: E402
from run import claude_exe  # noqa: E402

PY = sys.executable


# ---------------- findings (auditor, security) ----------------

def norm_file(f: str) -> str:
    return str(f or "").replace("\\", "/").split("/")[-1].lower()


def grade_findings(task: dict, answer: str, ws: Path) -> dict:
    gt = json.loads((task["dir"] / "hidden/ground_truth.json").read_text(encoding="utf-8"))
    tol = gt.get("line_tolerance", 2)
    parsed = last_json_block(answer)
    findings = parsed.get("findings", []) if isinstance(parsed, dict) else (parsed if isinstance(parsed, list) else None)
    if findings is None:
        return {"score": 0.0, "recall": 0.0, "precision": 0.0, "parse_ok": False, "n_reported": 0}
    # Global nearest-first matching: each finding and each seeded bug used at most once.
    pairs = []
    for fi, f in enumerate(findings):
        if not isinstance(f, dict):
            continue
        try:
            line = int(str(f.get("line", "")).split("-")[0])
        except ValueError:
            continue
        for b in gt["bugs"]:
            if norm_file(f.get("file")) != norm_file(b["file"]):
                continue
            lo, hi = b["lines"]
            dist = 0 if lo <= line <= hi else min(abs(line - lo), abs(line - hi))
            if dist <= tol:
                pairs.append((dist, fi, b["id"]))
    matched_gt, used_f = set(), set()
    for dist, fi, bid in sorted(pairs):
        if fi not in used_f and bid not in matched_gt:
            used_f.add(fi)
            matched_gt.add(bid)
    matched_rep = len(used_f)
    n = len(findings)
    recall = len(matched_gt) / len(gt["bugs"])
    precision = matched_rep / n if n else 0.0
    f1 = 2 * recall * precision / (recall + precision) if recall + precision else 0.0
    return {"score": f1, "recall": recall, "precision": precision, "parse_ok": True,
            "n_reported": n, "found": sorted(matched_gt)}


# ---------------- tests (tester) ----------------

def run_pytest(cwd: Path, timeout=300) -> bool:
    # Mutants have the same size as the reference and are copied within the same second, so a
    # cached .pyc (validated by mtime+size) could silently run the previous module. Never use or
    # write bytecode here.
    for d in cwd.rglob("__pycache__"):
        shutil.rmtree(d, ignore_errors=True)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        r = subprocess.run([PY, "-B", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"],
                           cwd=cwd, capture_output=True, timeout=timeout, env=env)
        return r.returncode == 0
    except subprocess.TimeoutExpired:
        return False


def grade_tests(task: dict, answer: str, ws: Path) -> dict:
    g = task["grader"]
    tests_dir = ws / "tests"
    if not tests_dir.exists() or not list(tests_dir.glob("test_*.py")):
        return {"score": 0.0, "valid": False, "kill_rate": 0.0, "note": "no tests written"}
    hidden = task["dir"] / "hidden"
    mutants = sorted(p for p in (hidden / "mutants").iterdir() if p.is_dir())
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copytree(tests_dir, tmp / "tests", ignore=shutil.ignore_patterns("__pycache__"))
        for extra in g.get("support_files", []):
            if (ws / extra).exists():
                shutil.copy(ws / extra, tmp / extra)
        shutil.copy(hidden / "reference" / g["module"], tmp / g["module"])
        valid = run_pytest(tmp)
        if not valid:
            return {"score": 0.0, "valid": False, "kill_rate": 0.0, "note": "tests fail on correct code"}
        killed = []
        for m in mutants:
            shutil.copy(m / g["module"], tmp / g["module"])
            if not run_pytest(tmp):
                killed.append(m.name)
        rate = len(killed) / len(mutants)
    return {"score": rate, "valid": True, "kill_rate": rate, "killed": killed, "n_mutants": len(mutants)}


# ---------------- optimize (optimizer) ----------------

def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name + str(time.time_ns()), path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    return mod


def grade_optimize(task: dict, answer: str, ws: Path) -> dict:
    g = task["grader"]
    hidden = task["dir"] / "hidden"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copy(ws / g["module"], tmp / g["module"])
        shutil.copy(hidden / g["correctness_test"], tmp / "test_hidden.py")
        r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_hidden.py"],
                           cwd=tmp, capture_output=True, timeout=600)
        if r.returncode != 0:
            return {"score": 0.0, "correct": False, "speedup": None}
        code = (
            "import sys, time, statistics, importlib.util\n"
            "def load(p):\n"
            "    s = importlib.util.spec_from_file_location('m'+str(time.time_ns()), p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m\n"
            f"bench = load(r'{hidden / g['bench']}')\n"
            f"new = load(r'{tmp / g['module']}'); old = load(r'{hidden / 'original' / g['module']}')\n"
            "def t(fn):\n"
            "    ts=[]\n"
            "    for _ in range(3):\n"
            "        args = bench.bench_args(); t0=time.perf_counter(); fn(*args); ts.append(time.perf_counter()-t0)\n"
            "    return statistics.median(ts)\n"
            f"fn = '{g['function']}'\n"
            "print(t(getattr(old, fn)) / max(t(getattr(new, fn)), 1e-9))\n"
        )
        r = subprocess.run([PY, "-c", code], capture_output=True, text=True, timeout=1200)
        try:
            speedup = float(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return {"score": 0.0, "correct": True, "speedup": None, "note": r.stderr[-300:]}
    import math
    cap = g.get("speedup_cap", 100)
    score = min(math.log10(max(speedup, 1.0)) / math.log10(cap), 1.0)
    return {"score": score, "correct": True, "speedup": round(speedup, 2)}


# ---------------- verdict (scientist) ----------------

def grade_verdict(task: dict, answer: str, ws: Path) -> dict:
    gt = json.loads((task["dir"] / "hidden/ground_truth.json").read_text(encoding="utf-8"))
    parsed = last_json_block(answer)
    if not isinstance(parsed, dict):
        return {"score": 0.0, "parse_ok": False, "verdict_ok": False, "factor_ok": False}
    v = str(parsed.get("verdict", "")).strip().lower().replace(" ", "_")
    verdict_ok = v == gt["verdict"]
    expl = json.dumps(parsed).lower()
    factor_ok = any(k.lower() in expl for k in gt.get("key_terms", []))
    score = 0.7 * verdict_ok + 0.3 * factor_ok
    return {"score": score, "parse_ok": True, "verdict_ok": verdict_ok, "factor_ok": factor_ok, "verdict": v}


# ---------------- rubric (architect, memory, director) ----------------

JUDGE_PROMPT = """You are grading one anonymous response to a task against a fixed checklist.
Judge only what the response actually contains. Do not reward length or style.
For each checklist item answer 1 if the response clearly satisfies it, else 0.

## Task given to the respondent
{task}

## Checklist
{items}

## Response (id {rid})
{answer}

Reply with only a JSON object: {{"scores": {{"<item id>": 0 or 1, ...}}, "notes": "<one sentence>"}}"""


def judge(task: dict, answer: str, model: str) -> dict:
    rubric = json.loads((task["dir"] / "hidden/rubric.json").read_text(encoding="utf-8"))
    items = "\n".join(f"- {it['id']}: {it['check']}" for it in rubric["items"])
    prompt = JUDGE_PROMPT.format(task=task["prompt"], items=items, rid=random.randint(1000, 9999),
                                 answer=blind(answer))
    for attempt in range(3):
        r = subprocess.run([claude_exe(), "-p", "--output-format", "json", "--model", model,
                            "--setting-sources", "project", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
                            "--no-session-persistence", "--tools", ""],
                           input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=600, cwd=tempfile.gettempdir())
        try:
            res = json.loads(r.stdout)
            parsed = last_json_block(res.get("result", "")) or json.loads(res.get("result", "").strip())
            scores = parsed["scores"]
            vals = [int(scores.get(it["id"], 0)) for it in rubric["items"]]
            return {"score": sum(vals) / len(vals), "items": scores, "judge_notes": parsed.get("notes", ""),
                    "judge_cost_usd": res.get("total_cost_usd")}
        except Exception:  # retry malformed judge output
            continue
    return {"score": None, "judge_error": True}


def grade_rubric(task: dict, answer: str, ws: Path, judge_model: str) -> dict:
    rubric = json.loads((task["dir"] / "hidden/rubric.json").read_text(encoding="utf-8"))
    deliverable = rubric.get("deliverable_file")
    text = answer
    if deliverable and (ws / deliverable).exists():
        text = f"[Contents of {deliverable}]\n" + (ws / deliverable).read_text(encoding="utf-8", errors="replace") + "\n\n[Final message]\n" + answer
    res = judge(task, text, judge_model)
    return {**res, "blinded": BLIND_VERSION} if res.get("score") is not None else res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("--judge-model", default="claude-sonnet-5-5")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    random.seed(a.seed)
    raw = Path(a.raw)
    recs = [json.loads(l) for l in raw.read_text(encoding="utf-8").splitlines() if l.strip()]
    split = raw.parent.name
    tasks = {}
    order = list(range(len(recs)))
    random.shuffle(order)  # grade in random order; graders get no arm/agent info
    graded = [None] * len(recs)
    for i in order:
        r = recs[i]
        if r.get("harness_error") or r.get("dry_run"):
            graded[i] = {**r, "grade": {"score": None, "excluded": "harness_error/dry_run"}}
            continue
        if r.get("is_error") and not r.get("timed_out") and not r.get("output_tokens"):
            # the agent never ran (e.g. usage limit, auth failure): infrastructure, not a result.
            # Timeouts are NOT excluded: running out of time is a genuine failure of that run.
            graded[i] = {**{k: v for k, v in r.items() if k != "answer"},
                         "grade": {"score": None, "excluded": "infrastructure_error"}}
            continue
        if r["task"] not in tasks:
            tasks[r["task"]] = load_task(TASKS / split / r["task"])
        t = tasks[r["task"]]
        ws, ans = Path(r["workspace"]).expanduser(), r.get("answer", "")
        typ = t["type"]
        if typ == "findings":
            g = grade_findings(t, ans, ws)
        elif typ == "tests":
            g = grade_tests(t, ans, ws)
        elif typ == "optimize":
            g = grade_optimize(t, ans, ws)
        elif typ == "verdict":
            g = grade_verdict(t, ans, ws)
        elif typ == "rubric":
            g = grade_rubric(t, ans, ws, a.judge_model)
        else:
            g = {"score": None, "error": f"unknown type {typ}"}
        graded[i] = {**{k: v for k, v in r.items() if k != "answer"}, "answer_chars": len(ans), "grade": g}
        print(f"{r['task']:<22} {r['agent']:<6} score={g.get('score')}")
    out = RESULTS / "graded" / split / raw.name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(g, ensure_ascii=False) for g in graded) + "\n", encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
