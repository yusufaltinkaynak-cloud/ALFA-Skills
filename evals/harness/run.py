#!/usr/bin/env python3
"""Run evaluation tasks with and without ALFA skills.

For each (task, agent, arm, repetition) a fresh workspace is created outside the
repository. Both arms get the identical prompt, model, tools and time limit; the
only difference is that the `skill` arm's workspace contains ALFA skills in the
agent's project skill directory (only the target for repair tasks, the collection
for older tasks). The prompt never mentions skills.

Usage:
  python evals/harness/run.py --split dev --agents claude --reps 2
  python evals/harness/run.py --split final --agents claude,codex --reps 3 --model claude-sonnet-5-5
  python evals/harness/run.py --split dev --tasks dev-auditor-1 --reps 1 --dry-run

Raw records go to results/raw/<split>/<run-id>.jsonl (one line per run).
"""
from __future__ import annotations

import argparse
import hashlib
import concurrent.futures as cf
import datetime as dt
import json
import re
import random
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import REPO, RESULTS, RUN_ROOT, SKILLS, list_tasks  # noqa: E402

def skills_fingerprint() -> str:
    """sha256 over every file under skills/ (relative path + bytes), so a run records exactly which skill text it used."""
    h = hashlib.sha256()
    for f in sorted(p for p in SKILLS.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        h.update(f.relative_to(SKILLS).as_posix().encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def repo_commit() -> str:
    try:
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout.strip()
        return sha + ("+dirty" if dirty else "") if sha else "unknown"
    except OSError:
        return "unknown"


def clip(text: str, limit: int = 120) -> str:
    """Strip the home path first, then shorten: cutting first can leave a partial user name."""
    return strip_home(text)[:limit]


def strip_home(line: str) -> str:
    """Replace the local home directory (plain and JSON-escaped) by ~ so records carry no user name."""
    home = str(Path.home())
    once = json.dumps(home)[1:-1]
    # longest first: skills_used holds json.dumps(tool input), i.e. the path escaped twice in the record
    for form in (json.dumps(once)[1:-1], once, home, Path.home().as_posix()):
        # case-insensitive: Windows tools sometimes print c:\users\<name>
        line = re.sub(re.escape(form), "~", line, flags=re.I)
    # any other spelling, e.g. Git Bash /c/Users/<name> or mixed separators
    sep = r"(?:\\|/)+"
    return re.sub(r"(?:[A-Za-z]:|/[A-Za-z])?" + sep + "users" + sep + re.escape(Path.home().name) + r"\b", "~", line, flags=re.I)


def claude_exe() -> str:
    """Real claude.exe (avoids cmd.exe argument mangling of the npm .cmd shim on Windows)."""
    w = shutil.which("claude")
    if w and sys.platform == "win32":
        exe = Path(w).parent / "node_modules/@anthropic-ai/claude-code/bin/claude.exe"
        if exe.exists():
            return str(exe)
    return w or "claude"


# Same allow-list in both arms. Shell is allowed (as a user approving commands would);
# runs happen in throwaway directories. v1 of the dev run used a python-only list, which
# blocked "cd skill && python script" in the skill arm and was changed after dev round 1.
CLAUDE_TOOLS = "Read,Grep,Glob,Edit,Write,Skill,Bash"
# shell commands that write files (heredocs, redirects, in-place edits, inline python)
BASH_WRITE = re.compile(r"<<|(?<![0-9&])>{1,2}\s*[^&\s]|\bsed\s+-i|\btee\b|\bpython3?\s+-(?:\s|$)|write_text\(|\bmv\b|\bcp\b")
SKILL_DIR = {"claude": ".claude/skills", "codex": ".agents/skills"}


def capture(cmd, prompt: str, ws: Path, timeout: int):
    """On timeout also stop CLI descendants before examining their workspace."""
    p = subprocess.Popen(cmd, cwd=ws, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                         start_new_session=sys.platform != "win32")
    try:
        out, err = p.communicate(prompt, timeout=timeout)
        return out, err, False
    except subprocess.TimeoutExpired:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
        else:
            import os
            import signal
            os.killpg(p.pid, signal.SIGKILL)
        out, err = p.communicate()
        return out, (err or "") + "\ntimeout", True


def prepare_workspace(task: dict, agent: str, arm: str, path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    src = task["dir"] / "workspace"
    if src.exists():
        shutil.copytree(src, path)
    else:
        path.mkdir(parents=True)
    if arm == "skill":
        dest = path / SKILL_DIR[agent]
        for s in sorted(SKILLS.iterdir()):
            if (s / "SKILL.md").exists():
                if task.get("skill_scope") == "target" and s.name != task["skill"]:
                    continue
                shutil.copytree(s, dest / s.name, ignore=shutil.ignore_patterns("__pycache__"))


def run_claude(prompt: str, ws: Path, model: str, timeout: int) -> dict:
    cmd = [claude_exe(), "-p", "--output-format", "stream-json", "--verbose",
           "--model", model, "--setting-sources", "project",
           "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
           "--no-session-persistence", "--allowedTools", CLAUDE_TOOLS]
    t0 = time.time()
    out, err, timed_out = capture(cmd, prompt, ws, timeout)
    rec = {"wall_s": round(time.time() - t0, 1), "timed_out": timed_out, "skills_used": [], "tool_calls": 0,
           "map_calls": 0}
    final = {}
    reads = 0
    # usage summed from assistant events, used if no result event arrives (timeout)
    usage_sum = {"input_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    seen_msgs = set()  # stream-json repeats a message's usage once per content block
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "assistant":
            for c in ev.get("message", {}).get("content", []):
                if c.get("type") == "tool_use":
                    rec["tool_calls"] += 1
                    inp = c.get("input", {})
                    name = c.get("name")
                    cmd = str(inp.get("command", "")) if name == "Bash" else ""
                    if name in ("Edit", "Write", "MultiEdit", "NotebookEdit") or (cmd and BASH_WRITE.search(cmd)):
                        rec.setdefault("reads_before_edit", reads)
                    elif name in ("Read", "Grep", "Glob"):
                        reads += 1
                    if "map.py" in cmd:
                        rec["map_calls"] += 1
                    if c.get("name") == "Skill":
                        rec["skills_used"].append(inp.get("skill") or inp.get("command") or str(inp))
                    elif "skills/alfa-" in json.dumps(inp) or "skills\\\\alfa-" in json.dumps(inp):
                        rec["skills_used"].append("file:" + clip(json.dumps(inp)))
        if ev.get("type") == "assistant" and ev.get("message", {}).get("id") not in seen_msgs:
            seen_msgs.add(ev.get("message", {}).get("id"))
            mu = ev.get("message", {}).get("usage") or {}
            for k in usage_sum:
                usage_sum[k] += mu.get(k, 0) or 0
        if ev.get("type") == "result":
            final = ev
    u = final.get("usage", {})
    if not final:
        rec["usage_from_events"] = True
        u = dict(usage_sum)
    rec.update({
        "answer": final.get("result", ""),
        "is_error": final.get("is_error", True) or timed_out,
        "cost_usd": final.get("total_cost_usd"),
        "input_tokens": u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0),
        "output_tokens": u.get("output_tokens", 0),
        "uncached_input_tokens": u.get("input_tokens", 0),
        "cache_read_tokens": u.get("cache_read_input_tokens", 0),
        "cache_creation_tokens": u.get("cache_creation_input_tokens", 0),
        # with no result event (timeout), count turns as distinct assistant messages
        "num_turns": final.get("num_turns") if final else len(seen_msgs - {None}),
        "num_turns_from_events": not final,
        "models_reported": sorted(final.get("modelUsage", {})),
        "permission_denials": final.get("permission_denials", []),
        "stderr_tail": (err or "")[-500:],
    })
    return rec


def run_codex(prompt: str, ws: Path, model: str | None, timeout: int) -> dict:
    # Isolation: ignore the user's config.toml (plugins, MCP servers, projects), disable memories
    # (they could carry information between runs/arms), no session persistence.
    cmd = [shutil.which("codex") or "codex", "exec", "--json", "--ephemeral", "--ignore-user-config",
           "--skip-git-repo-check", "--sandbox", "workspace-write",
           "-c", "features.memories=false", "-c", "memories.use_memories=false",
           "-c", "memories.generate_memories=false", "-C", str(ws)]
    if sys.platform == "win32":
        cmd[3:3] = ["-c", "windows.sandbox=elevated"]  # the default Windows sandbox blocks workspace reads
    if model:
        cmd += ["-m", model]
    cmd.append("-")
    t0 = time.time()
    out, err, timed_out = capture(cmd, prompt, ws, timeout)
    rec = {"wall_s": round(time.time() - t0, 1), "timed_out": timed_out, "skills_used": [], "tool_calls": 0}
    answer, inp_tok, out_tok, failed = "", 0, 0, False
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        typ = ev.get("type", "")
        item = ev.get("item", {})
        if typ == "item.completed":
            if item.get("type") == "agent_message":
                answer = item.get("text", answer)
            else:
                rec["tool_calls"] += 1
                blob = json.dumps(item)
                if "skills/alfa-" in blob or "skills\\\\alfa-" in blob:
                    rec["skills_used"].append(clip(blob))
        elif typ == "turn.completed":
            u = ev.get("usage", {})
            inp_tok += u.get("input_tokens", 0)
            out_tok += u.get("output_tokens", 0) + u.get("reasoning_output_tokens", 0)
        elif typ in ("turn.failed", "error"):
            failed = True
    rec.update({"answer": answer, "is_error": failed or timed_out or not answer, "cost_usd": None,
                "input_tokens": inp_tok, "output_tokens": out_tok, "num_turns": None,
                "stderr_tail": (err or "")[-500:]})
    return rec


def one_run(task, agent, arm, rep, model, codex_model, timeout, run_id, dry, provenance=None):
    # Arm-neutral directory name: the path is visible to the agent and may be quoted in
    # its answer, so it must not contain the arm label (blind grading).
    ws = RUN_ROOT / run_id / uuid.uuid4().hex[:12]
    prepare_workspace(task, agent, arm, ws)
    base = {"run_id": run_id, "task": task["id"], "skill": task["skill"], "type": task["type"],
            "agent": agent, "arm": arm, "rep": rep, "workspace": str(ws),  # absolute here; the home directory is replaced by ~ when written
            "model": model if agent == "claude" else (codex_model or "default"),
            "started": dt.datetime.now(dt.timezone.utc).isoformat(), **(provenance or {})}
    if task.get("skill_scope"):
        base["skill_scope"] = task["skill_scope"]
    task_hash = hashlib.sha256()
    for f in sorted(p for p in task["dir"].rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        task_hash.update(f.relative_to(task["dir"]).as_posix().encode() + b"\0" + f.read_bytes() + b"\0")
    base["task_sha256"] = task_hash.hexdigest()
    if dry:
        return {**base, "dry_run": True}
    rec = run_claude(task["prompt"], ws, model, timeout) if agent == "claude" else run_codex(task["prompt"], ws, codex_model, timeout)
    if task["type"] == "functional":
        rec["submission"] = {rel: (ws / rel).read_text(encoding="utf-8", errors="replace")
                             for rel in task["grader"]["editable"] if (ws / rel).is_file()}
    return {**base, **rec}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "final", "short", "r3", "repair", "gap", "imp"])
    ap.add_argument("--agents", default="claude")
    ap.add_argument("--arms", default="control,skill")
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--tasks", help="comma-separated task ids")
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--codex-model")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--seed", type=int, default=23, help="randomize job order reproducibly")
    a = ap.parse_args()

    tasks = list_tasks(a.split, a.tasks.split(",") if a.tasks else None)
    run_id = dt.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:4]
    jobs = [(t, ag, arm, r) for r in range(1, a.reps + 1) for t in tasks
            for ag in a.agents.split(",") for arm in a.arms.split(",")]
    random.Random(a.seed).shuffle(jobs)
    provenance = {"repo_commit": repo_commit(), "skills_sha256": skills_fingerprint(),
                  "order_seed": a.seed, "timeout_s": a.timeout, "workers": a.workers}
    out = RESULTS / "raw" / a.split / f"{run_id}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    print(f"{len(jobs)} runs -> {out}  {provenance}")
    with cf.ThreadPoolExecutor(a.workers) as ex, out.open("a", encoding="utf-8") as fh:
        futs = {ex.submit(one_run, t, ag, arm, r, a.model, a.codex_model, a.timeout, run_id, a.dry_run, provenance): (t["id"], ag, arm, r)
                for t, ag, arm, r in jobs}
        for f in cf.as_completed(futs):
            key = futs[f]
            try:
                rec = f.result()
            except Exception as exc:  # keep going; record the failure
                rec = dict(zip(("task", "agent", "arm", "rep"), key), run_id=run_id, harness_error=repr(exc))
            fh.write(strip_home(json.dumps(rec, ensure_ascii=False)) + "\n")
            fh.flush()
            print(f"done {key} err={rec.get('is_error')} skills={len(rec.get('skills_used', []))} t={rec.get('wall_s')}s")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
