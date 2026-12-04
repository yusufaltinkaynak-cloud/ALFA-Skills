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
import concurrent.futures as cf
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
from functional import grade_functional  # noqa: E402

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


SKILL_DIRS = (".claude", ".agents")


def _agent_files(ws: Path):
    """Files in the workspace outside the installed-skill directories and caches."""
    for p in sorted(ws.rglob("*")):
        rel = p.relative_to(ws)
        if p.is_file() and not (set(rel.parts) & {*SKILL_DIRS, "__pycache__", ".pytest_cache"}):
            yield p, rel


def find_tests(ws: Path) -> list[Path]:
    """Test files the agent wrote: tests/test_*.py, or (short prompts name no location) any
    test_*.py / *_test.py elsewhere in the workspace."""
    tests_dir = ws / "tests"
    if tests_dir.exists() and list(tests_dir.glob("test_*.py")):
        return [tests_dir]
    return [p for p, rel in _agent_files(ws) if p.suffix == ".py" and (p.name.startswith("test_") or p.stem.endswith("_test"))]


def grade_tests(task: dict, answer: str, ws: Path) -> dict:
    g = task["grader"]
    found = find_tests(ws)
    if not found:
        return {"score": 0.0, "valid": False, "kill_rate": 0.0, "note": "no tests written"}
    hidden = task["dir"] / "hidden"
    mutants = sorted(p for p in (hidden / "mutants").iterdir() if p.is_dir())
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        if found[0].is_dir():
            shutil.copytree(found[0], tmp / "tests", ignore=shutil.ignore_patterns("__pycache__"))
        else:
            (tmp / "tests").mkdir()
            for f in found:
                shutil.copy(f, tmp / "tests" / f.name)
            if (ws / "conftest.py").exists():
                shutil.copy(ws / "conftest.py", tmp / "tests" / "conftest.py")
        for extra in g.get("support_files", []):
            if (ws / extra).exists():
                shutil.copy(ws / extra, tmp / extra)
        shutil.copy(hidden / "reference" / g["module"], tmp / g["module"])
        tmp_files = list((tmp / "tests").rglob("*.py"))
        tmp_texts = [f.read_text(encoding="utf-8", errors="replace") for f in tmp_files]
        valid = run_pytest(tmp)
        if not valid:
            return {"score": 0.0, "valid": False, "kill_rate": 0.0, "note": "tests fail on correct code"}
        killed = []
        for m in mutants:
            shutil.copy(m / g["module"], tmp / g["module"])
            if not run_pytest(tmp):
                killed.append(m.name)
        rate = len(killed) / len(mutants)
    n_tests = sum(s.count("def test_") for s in tmp_texts)
    return {"score": rate, "valid": True, "kill_rate": rate, "killed": killed, "n_mutants": len(mutants), "n_tests": n_tests}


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
            return {"score": 0.0, "correct": False, "speedup": None, "log_speedup": 0.0}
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
    # Round 3: the capped score hid large differences above the cap (e.g. 95x vs 300x).
    # log_speedup is uncapped; an incorrect result counts as no speed-up (0).
    return {"score": score, "correct": True, "speedup": round(speedup, 2),
            "log_speedup": math.log10(max(speedup, 1.0))}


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


def call_judge(prompt: str, model: str):
    """One tool-less, settings-free model call; returns (parsed JSON or None, cost)."""
    r = subprocess.run([claude_exe(), "-p", "--output-format", "json", "--model", model,
                        "--setting-sources", "project", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
                        "--no-session-persistence", "--tools", ""],
                       input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=600, cwd=tempfile.gettempdir())
    res = json.loads(r.stdout)
    parsed = last_json_block(res.get("result", "")) or json.loads(res.get("result", "").strip())
    return parsed, res.get("total_cost_usd")


def judge(task: dict, answer: str, model: str) -> dict:
    rubric = json.loads((task["dir"] / "hidden/rubric.json").read_text(encoding="utf-8"))
    items = "\n".join(f"- {it['id']}: {it['check']}" for it in rubric["items"])
    prompt = JUDGE_PROMPT.format(task=task["prompt"], items=items, rid=random.randint(1000, 9999),
                                 answer=blind(answer))
    for attempt in range(3):
        try:
            parsed, cost = call_judge(prompt, model)
            scores = parsed["scores"]
            vals = [int(scores.get(it["id"], 0)) for it in rubric["items"]]
            return {"score": sum(vals) / len(vals), "items": scores, "judge_notes": parsed.get("notes", ""),
                    "judge_cost_usd": cost}
        except Exception:  # retry malformed judge output
            continue
    return {"score": None, "judge_error": True}


def agent_output_text(task: dict, answer: str, ws: Path, limit: int = 60000) -> str:
    """Final message plus every text file the agent created or changed (short prompts name no
    output file, so the deliverable may be anywhere). Unchanged task files are left out."""
    base_ws = task["dir"] / "workspace"
    parts = []
    for p, rel in _agent_files(ws):
        orig = base_ws / rel
        try:
            data = p.read_bytes()
            if orig.exists() and orig.read_bytes() == data:
                continue
            parts.append(f"[Contents of {rel.as_posix()}]\n" + data.decode("utf-8", "replace")[:limit // 2])
        except OSError:
            continue
    files = "\n\n".join(parts)[:limit]
    return (files + "\n\n[Final message]\n" + answer) if files else answer


def grade_rubric(task: dict, answer: str, ws: Path, judge_model: str) -> dict:
    rubric = json.loads((task["dir"] / "hidden/rubric.json").read_text(encoding="utf-8"))
    deliverable = rubric.get("deliverable_file")
    text = answer
    if task.get("base"):
        text = agent_output_text(task, answer, ws)
    elif deliverable and (ws / deliverable).exists():
        text = f"[Contents of {deliverable}]\n" + (ws / deliverable).read_text(encoding="utf-8", errors="replace") + "\n\n[Final message]\n" + answer
    res = judge(task, text, judge_model)
    return {**res, "blinded": BLIND_VERSION} if res.get("score") is not None else res


# ---------------- free-form answers (short prompts give no output format) ----------------

FINDINGS_JUDGE = """You are grading one anonymous code-review response against a hidden list of known defects.

## Known defects
{bugs}

## Response (id {rid})
{answer}

Instructions:
1. List every distinct problem the response presents as a defect, bug, vulnerability or issue
   that should be fixed (including ones it calls minor). Do NOT list items the response itself
   labels as purely stylistic, optional, or a nice-to-have suggestion. Merge duplicates.
2. For each known defect, answer 1 if the response identifies that same defect (same place and
   same nature of the problem; naming only the function or a different problem there is 0), else 0.
Reply with only a JSON object:
{{"reported": ["<short label of each distinct defect claimed>"], "found": {{"<defect id>": 0 or 1, ...}}}}"""


def grade_findings_free(task: dict, answer: str, ws: Path, model: str) -> dict:
    gt = json.loads((task["dir"] / "hidden/ground_truth.json").read_text(encoding="utf-8"))
    bugs = "\n".join(f"- {b['id']}: {b['file']} lines {b['lines'][0]}-{b['lines'][1]}: {b['desc']}" for b in gt["bugs"])
    prompt = FINDINGS_JUDGE.format(bugs=bugs, rid=random.randint(1000, 9999), answer=blind(answer))
    for attempt in range(3):
        try:
            parsed, cost = call_judge(prompt, model)
            found = sorted(b["id"] for b in gt["bugs"] if int(parsed["found"].get(b["id"], 0)))
            n = max(len(parsed["reported"]), len(found))
            recall = len(found) / len(gt["bugs"])
            precision = len(found) / n if n else 0.0
            f1 = 2 * recall * precision / (recall + precision) if recall + precision else 0.0
            return {"score": f1, "recall": recall, "precision": precision, "n_reported": n, "found": found,
                    "reported": parsed["reported"], "judge_cost_usd": cost, "blinded": BLIND_VERSION}
        except Exception:
            continue
    return {"score": None, "judge_error": True}


VERDICT_EXTRACT = """Read one anonymous answer to the question below and record its conclusion. Do not judge
whether it is right; only report what it concludes, using its own reasoning.

## Question that was asked
{task}

## Answer (id {rid})
{answer}

Map the answer's overall conclusion about the claim to one of: "supported" (the claim holds),
"not_supported" (the claim does not hold / is misleading / the effect is absent or much smaller or
attributable to something else), "inconclusive" (the answer says the data cannot decide), or
"none" (no conclusion given). Reply with only a JSON object:
{{"verdict": "...", "key_factor": "<the main reason the answer gives, in its own words>", "effect": "<its effect estimate, if any>"}}"""


def grade_verdict_free(task: dict, answer: str, ws: Path, model: str) -> dict:
    prompt = VERDICT_EXTRACT.format(task=task["prompt"], rid=random.randint(1000, 9999), answer=blind(answer))
    for attempt in range(3):
        try:
            parsed, cost = call_judge(prompt, model)
            if not isinstance(parsed, dict) or "verdict" not in parsed:
                continue
            g = grade_verdict(task, "```json\n" + json.dumps(parsed) + "\n```", ws)
            return {**g, "extracted": parsed, "judge_cost_usd": cost, "blinded": BLIND_VERSION}
        except Exception:
            continue
    return {"score": None, "judge_error": True}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("--judge-model", default="claude-sonnet-5-5")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    random.seed(a.seed)
    raw = Path(a.raw)
    recs = [json.loads(l) for l in raw.read_text(encoding="utf-8").splitlines() if l.strip()]
    split = raw.parent.name
    tasks = {}
    order = list(range(len(recs)))
    random.shuffle(order)  # grade in random order; graders get no arm/agent info
    graded = [None] * len(recs)
    local, judged = [], []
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
        free = bool(t.get("base"))  # short prompt: no output contract, a judge reads the free text
        (judged if t["type"] == "rubric" or (free and t["type"] in ("findings", "verdict")) else local).append(i)

    def grade_one(i):
        r = recs[i]
        t = tasks[r["task"]]
        ws, ans = Path(r["workspace"]).expanduser(), r.get("answer", "")
        typ, free = t["type"], bool(t.get("base"))
        if typ == "findings" and free:
            g = grade_findings_free(t, ans, ws, a.judge_model)
        elif typ == "verdict" and free:
            g = grade_verdict_free(t, ans, ws, a.judge_model)
        elif typ == "findings":
            g = grade_findings(t, ans, ws)
        elif typ == "tests":
            g = grade_tests(t, ans, ws)
        elif typ == "optimize":
            g = grade_optimize(t, ans, ws)
        elif typ == "verdict":
            g = grade_verdict(t, ans, ws)
        elif typ == "functional":
            g = grade_functional(t, ans, ws)
        elif typ == "rubric":
            g = grade_rubric(t, ans, ws, a.judge_model)
        else:
            g = {"score": None, "error": f"unknown type {typ}"}
        graded[i] = {**{k: v for k, v in r.items() if k != "answer"}, "answer_chars": len(ans), "grade": g}
        print(f"{r['task']:<22} {r['agent']:<6} score={g.get('score')}", flush=True)

    # Local graders run one at a time (benchmarks must not compete for the CPU); judge calls in parallel.
    for i in local:
        grade_one(i)
    with cf.ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(grade_one, judged))
    out = RESULTS / "graded" / split / raw.name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(g, ensure_ascii=False) for g in graded) + "\n", encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
