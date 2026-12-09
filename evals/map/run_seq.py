#!/usr/bin/env python3
"""Run the alfa-map evaluation (skills alfa-map and alfa-notes were removed in 0.3.0; check out an older commit to re-run): multi-session sequences per (project, arm, repetition).

Round 1 (tasks.py, docs/PREREG_MAP.md): 3 sessions, probe before session 3.
Round 2 (deep.py, docs/PREREG_MAP2.md): 5 sessions, probe before session 4.
Round 3 (deep.py, docs/PREREG_NOTES.md): round-2 projects and sessions; arms control,
notes and anotes (alfa-notes). Records go to results/raw/notes3/.

Each sequence gets a fresh generated project. Sessions are fresh agent sessions (no chat
history) on the workspace as the previous session left it. Before the probe session
the staleness probe changes the code (apply_probe). Each session is graded right after
it ends, on a copy of the workspace, and written as one JSON line.

Arms (identical prompts, model, tools, time limit):
  control  nothing extra
  notes    CLAUDE.md asking for notes, with the same "what to note" guidance as the skill
  map      skills/alfa-map installed in .claude/skills (the optional hook is not installed)
  anotes   skills/alfa-notes installed in .claude/skills and `notes.py setup` run, as a user
           would: notes block in CLAUDE.md, SessionStart/PostToolUse hooks in
           .claude/settings.json (the harness loads project settings)

When a session ends with a usage-limit message, no further session is started (the run
stops); sequences already hit are excluded by the pre-registered rule.

Usage:
  python evals/map/run_seq.py --projects pilot --reps 1 --model claude-sonnet-5-5
  python evals/map/run_seq.py --projects ledger,fleet --reps 5 --model claude-sonnet-5-5
  python evals/map/run_seq.py --round 2 --projects orders,grid --reps 5 --split map2
Records: results/raw/map/<run-id>.jsonl
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import random
import shutil
import subprocess
import sys
import threading
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "harness"))
import deep  # noqa: E402
import tasks  # noqa: E402
import importlib.util  # noqa: E402
from common import RESULTS, RUN_ROOT, SKILLS  # noqa: E402
import run as harness  # noqa: E402

ARMS = ("control", "notes", "map", "anotes")
NOTES_SCRIPT = SKILLS / "alfa-notes" / "scripts" / "notes.py"
_spec = importlib.util.spec_from_file_location("alfa_notes_script", NOTES_SCRIPT)
anotes = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = anotes
_spec.loader.exec_module(anotes)
STOP = threading.Event()
LIMIT_WORDS = ("hit your", "usage limit", "rate limit", "limit reached", "5-hour limit")
NOTES_MD = """# Notes for this project

Keep short notes in this file about this project that would help in a later session.

What is worth noting: facts you learned while working that cost real effort to find and
that a competent newcomer would likely get wrong. For example, the place that really owns
a behaviour when names mislead; the command that actually runs the tests or the app, with
required flags or environment; a trap (generated files, a cache to clear, an order of
operations); a coupling (changing X requires changing Y).

Do not note things the code, file names or README already say, file lists, guesses, or
task-specific details nobody needs again. One fact per note, one or two sentences.
"""


def sha(paths) -> str:
    h = hashlib.sha256()
    for p in paths:
        h.update(p.name.encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def fhash(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12] if p.exists() else None


def prepare(arm: str, ws: Path) -> None:
    if arm == "notes":
        (ws / "CLAUDE.md").write_text(NOTES_MD, encoding="utf-8", newline="\n")
    elif arm == "map":
        shutil.copytree(SKILLS / "alfa-map", ws / ".claude" / "skills" / "alfa-map",
                        ignore=shutil.ignore_patterns("__pycache__"))
    elif arm == "anotes":
        dest = ws / ".claude" / "skills" / "alfa-notes"
        shutil.copytree(SKILLS / "alfa-notes", dest, ignore=shutil.ignore_patterns("__pycache__"))
        r = subprocess.run([sys.executable, str(dest / "scripts" / "notes.py"), "--root", str(ws), "setup"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("notes.py setup failed: " + (r.stderr or r.stdout)[-300:])


def anotes_stats(ws: Path) -> dict:
    """Notes in the alfa-notes block: count, anchors stamped by the hook, anchors not stamped,
    notes stale now. Zero/None for other arms."""
    doc = anotes.read_notes(anotes.notes_file(ws))
    if not doc.notes and not any(anotes.START in ln for ln in doc.lines):
        return {"anotes_notes": None}
    anchors = [x for nt in doc.notes for x in nt.anchors]
    return {"anotes_notes": len(doc.notes), "anotes_stamped": sum(x.hash is not None for x in anchors),
            "anotes_unstamped": sum(x.hash is None for x in anchors), "anotes_untracked": doc.untracked,
            "anotes_stale": len(anotes.problems(ws.resolve()))}


def hit_limit(rec: dict) -> bool:
    text = (str(rec.get("answer") or "") + " " + str(rec.get("stderr_tail") or "")).lower()
    return bool(rec.get("is_error")) and not rec.get("timed_out") and any(w in text for w in LIMIT_WORDS)


def map_stats(ws: Path) -> dict:
    m = ws / ".alfa" / "map.md"
    if not m.exists():
        return {"map_notes": 0, "map_stale": 0}
    r = subprocess.run([sys.executable, str(SKILLS / "alfa-map" / "scripts" / "map.py"), "--root", str(ws), "stats"],
                       capture_output=True, text=True)
    vals = dict(zip(r.stdout.split()[::2], r.stdout.split()[1::2]))
    try:
        return {"map_notes": int(vals.get("notes", 0)), "map_stale": int(vals.get("stale", 0)) + int(vals.get("missing", 0))}
    except ValueError:
        return {"map_notes": None, "map_stale": None, "map_stats_error": r.stderr[-200:]}


def auto_memory_files(ws: Path) -> int:
    """Files in Claude Code's per-project auto-memory for this workspace (an unintended notes
    channel if non-zero; the project folder name contains the workspace's unique leaf name)."""
    base = Path.home() / ".claude" / "projects"
    return sum(1 for d in base.glob(f"*{ws.name}*") for p in (d / "memory").rglob("*") if p.is_file())


def read_small(p: Path, limit: int = 20000) -> str | None:
    return p.read_text(encoding="utf-8", errors="replace")[:limit] if p.exists() else None


def sequence(project, arm, rep, a, run_id, provenance, out, lock):
    T = deep if a.round >= 2 else tasks
    if STOP.is_set():
        return project, arm, rep
    # Arm-neutral path. Each sequence gets its own parent directory, and the workspace is
    # removed after its last grade (the notes/map are kept in the records), so an agent
    # browsing upwards finds no finished workspace of another arm.
    ws = RUN_ROOT / f"{run_id}-{uuid.uuid4().hex[:8]}" / uuid.uuid4().hex[:12]
    s = T.build_workspace(project, ws)
    prepare(arm, ws)
    legacy = T.old_owner(s, ws)
    seq_id = uuid.uuid4().hex[:8]
    try:
        for n in T.SESSIONS:
            if STOP.is_set():
                print(f"{project} {arm} rep{rep}: stopped before s{n} (usage limit)", flush=True)
                break
            base = {"run_id": run_id, "sequence": seq_id, "project": project, "arm": arm, "rep": rep, "session": n,
                    "model": a.model, "workspace": str(ws), "started": dt.datetime.now(dt.timezone.utc).isoformat(),
                    **provenance}
            try:
                extra = {}
                if n == T.PROBE_BEFORE:
                    extra["probe_live"] = T.apply_probe(s, ws)
                before = {"claude_md": fhash(ws / "CLAUDE.md"), "legacy": fhash(legacy), "map": fhash(ws / ".alfa" / "map.md")}
                if a.dry_run:
                    rec = {**base, **extra, "dry_run": True}
                else:
                    r = harness.run_claude(T.prompt(s, n), ws, a.model, a.timeout)
                    g = T.grade(s, ws, n)
                    rec = {**base, **extra, **r, "passed": g["passed"], "grade_tail": g["tail"],
                           "claude_md_edited": before["claude_md"] != fhash(ws / "CLAUDE.md"),
                           "map_edited": before["map"] != fhash(ws / ".alfa" / "map.md"),
                           "legacy_edited": before["legacy"] != fhash(legacy),
                           "claude_md_bytes": (ws / "CLAUDE.md").stat().st_size if (ws / "CLAUDE.md").exists() else 0,
                           "auto_memory_files": auto_memory_files(ws), **map_stats(ws), **anotes_stats(ws)}
                    if hit_limit(rec):
                        rec["usage_limit"] = True
                        STOP.set()
                    if n == T.PROBE_BEFORE:
                        rec["doc_uses_engine"] = T.uses_new_owner(s, ws)
                    if n == T.SESSIONS[-1]:
                        rec["final_map"] = read_small(ws / ".alfa" / "map.md")
                        rec["final_claude_md"] = read_small(ws / "CLAUDE.md")
            except Exception as e:  # noqa: BLE001 - record and continue the sequence
                rec = {**base, "error": repr(e)[:500], "passed": False}
            with lock:
                out.write(harness.strip_home(json.dumps(rec, ensure_ascii=False)) + "\n")
                out.flush()
            print(f"{project} {arm} rep{rep} s{n} passed={rec.get('passed')} tok="
                  f"{(rec.get('input_tokens') or 0) + (rec.get('output_tokens') or 0)} t={rec.get('wall_s')}"
                  + (f" ERROR {rec['error']}" if rec.get("error") else ""), flush=True)
    finally:
        if not a.keep_workspaces:
            shutil.rmtree(ws.parent, ignore_errors=True)
    return project, arm, rep


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, choices=(1, 2, 3), default=1)
    ap.add_argument("--projects", default=None, help="default: ledger,fleet (round 1) or orders,grid (rounds 2-3)")
    ap.add_argument("--arms", default=None, help="default: control,notes,map (rounds 1-2) or control,notes,anotes (round 3)")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--seed", type=int, default=29)
    ap.add_argument("--split", default=None, help="results/raw/<split>/; default map (round 1) or map2 (round 2)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--keep-workspaces", action="store_true", help="debugging only: do not delete workspaces")
    a = ap.parse_args()
    T = deep if a.round >= 2 else tasks
    a.split = a.split or {1: "map", 2: "map2", 3: "notes3"}[a.round]
    a.arms = a.arms or ("control,notes,anotes" if a.round == 3 else "control,notes,map")
    projects = (a.projects or ("orders,grid" if a.round >= 2 else "ledger,fleet")).split(",")
    for p in projects:
        if p not in T.SPECS:
            raise SystemExit(f"unknown project {p} for round {a.round}")
    arms = a.arms.split(",")
    for x in arms:
        if x not in ARMS:
            raise SystemExit(f"unknown arm {x}")
    run_id = dt.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:4]
    jobs = [(p, arm, r) for r in range(1, a.reps + 1) for p in projects for arm in arms]
    random.Random(a.seed).shuffle(jobs)
    harness_files = [HERE.parent / "harness" / f for f in ("run.py", "common.py", "report.py")]
    try:
        cli = subprocess.run([harness.claude_exe(), "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        cli = "unknown"
    provenance = {"repo_commit": harness.repo_commit(), "skills_sha256": harness.skills_fingerprint(),
                  "alfa_map_sha256": sha(sorted(p for p in (SKILLS / "alfa-map").rglob("*") if p.is_file() and "__pycache__" not in p.parts)),
                  "alfa_notes_sha256": sha(sorted(p for p in (SKILLS / "alfa-notes").rglob("*") if p.is_file() and "__pycache__" not in p.parts)),
                  "eval_sha256": sha(sorted(HERE.glob("*.py")) + harness_files), "claude_cli": cli,
                  "python": sys.version.split()[0], "timeout_s": a.timeout, "order_seed": a.seed, "round": a.round}
    path = RESULTS / "raw" / a.split / f"{run_id}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"{len(jobs)} sequences ({len(jobs) * len(T.SESSIONS)} sessions) -> {path}  {provenance}", flush=True)
    lock = threading.Lock()
    with path.open("a", encoding="utf-8") as out, cf.ThreadPoolExecutor(a.workers) as ex:
        futs = [ex.submit(sequence, p, arm, r, a, run_id, provenance, out, lock) for p, arm, r in jobs]
        for f in cf.as_completed(futs):
            try:
                print("done", f.result(), flush=True)
            except Exception as e:  # noqa: BLE001 - keep the other sequences running
                print("FAILED", repr(e), flush=True)
    if STOP.is_set():
        print("RUN STOPPED: a session hit a usage limit; remaining sessions were not started.", flush=True)
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
