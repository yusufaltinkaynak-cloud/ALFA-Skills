"""Shared helpers for the ALFA-Skills evaluation harness."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TASKS = REPO / "evals" / "tasks"
SKILLS = REPO / "skills"
RESULTS = REPO / "results"
# Runs happen OUTSIDE the repository so the control arm cannot discover skills/ by walking up.
RUN_ROOT = Path(os.environ.get("ALFA_EVAL_RUNS", Path.home() / ".alfa-skills-evals"))

JSON_BLOCK = re.compile(r"```json\s*(.*?)```", re.S)


def load_task(task_dir: Path) -> dict:
    t = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
    t["prompt"] = (task_dir / t.get("prompt_file", "prompt.md")).read_text(encoding="utf-8")
    # A "short" task reuses the workspace and hidden grading material of a final task ("base")
    # and only replaces the prompt.
    t["dir"] = TASKS / "final" / t["base"] if t.get("base") else task_dir
    return t


def list_tasks(split: str, only: list[str] | None = None) -> list[dict]:
    out = []
    for d in sorted((TASKS / split).iterdir()):
        if (d / "task.json").exists() and (not only or d.name in only):
            out.append(load_task(d))
    return out


def last_json_block(text: str):
    """Return the last ```json block in text parsed, or None."""
    blocks = JSON_BLOCK.findall(text or "")
    for b in reversed(blocks):
        try:
            return json.loads(b)
        except json.JSONDecodeError:
            continue
    # fallback: a bare JSON object at the very end
    m = re.search(r"(\{[\s\S]*\})\s*$", text or "")
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            return None
    return None


# ---------------- blinding ----------------
# Text shown to an LLM judge must not reveal which arm produced it. Agents in the skill
# arm sometimes quote their workspace path (which contained the arm label before
# 2026-12-02), the skill folder, a skill name, a bundled script, or talk about running
# (or not running) the skill's checker. Replacing words with placeholders is not enough:
# a sentence like "I did not run the <guide>'s validator" still marks the arm, and the
# placeholder itself would only ever appear in skill-arm texts. So every sentence or line
# that contains such a trace is removed entirely, in both arms alike. Only the user's
# home directory is replaced in place (it appears in both arms and carries no arm
# information). Ordinary uses of "skill" ("team skills", "a skills gap") are kept.
BLIND_VERSION = 3  # 1: word placeholders (superseded); 2: sentence removal; 3: + bare .claude/.agents and "the skills" (2026-12-04)
BUNDLED_SCRIPTS = ("check_plan", "decisions", "permutation_test", "mutate", "bench",
                   "scan_sinks", "check_findings")
_LEAK = re.compile("|".join([
    r"\.alfa-skills-evals",                                   # run root (any path form)
    r"[\\/](control|skill)[\\/]r\d+\b",                       # arm label in old run paths
    r"\.(claude|agents)[\\/]skills\b",                        # skill install dirs
    r"\bSKILL\.md\b",
    r"\balfa[-_ ]?[a-z]*\b",                                  # skill names / brand
    r"\b(" + "|".join(BUNDLED_SCRIPTS) + r")\.py\b",          # bundled scripts
    r"\bcheck_plan\b|\bpermutation_test\b|\bscan_sinks\b|\bcheck_findings\b",
    r"\b(the|this|that|its)\s+skill\b(?!\s+(set|level|gap|mix|base)s?\b)",   # singular only: "the skills the team has" is fine
    r"\b(bundled|installed)\s+skills?\b",
    r"\bskills?['’]s?\s",                                     # skill's / skills'
    r"\bskill[- ](folder|directory|dir|arm|instructions?|procedure|tool|file|template|script|checklist|workflow|guidance)\b",
    r"\bSkill\s+tool\b",
    r"\b(with|no|without)[- ]skills?\b",
    r"\b(plan[- ](checker|validator)|log script|validator script|decision[- ]log script)\b",
    r"(?<![\w.])\.(claude|agents)\b",                       # bare .claude / .agents folder (v3)
    r"\bthe (installed |bundled |available )?skills\b(?!\s+(gap|set|level|mix|base|of|needed|required)\b)",  # v3
]), re.I)
_HOME = [
    (re.compile(r"[A-Za-z]:[\\/]Users[\\/][^\\/\s`'\"()<>]+", re.I), "~"),
    (re.compile(r"/(home|Users)/[^/\s`'\"()<>]+"), "~"),
]
# a sentence ends at . ! ? followed by whitespace/end, or at a newline ("1.2", "a.md" stay inside)
_SENT = re.compile(r"(?:[^\n.!?]|[.!?]+(?![\s.!?]|$))*(?:[.!?]+(?=\s|$)|\n|$)")


def blind(text: str) -> str:
    """Drop every sentence/line that reveals the arm; replace the home directory with ~."""
    # HTML comments come from the skills' templates (e.g. the decision-log asset); drop them in both arms
    text = re.sub(r"<!--.*?-->\n?", "", text or "", flags=re.S)
    out = []
    for m in _SENT.finditer(text):
        piece = m.group(0)
        if not piece:
            continue
        if _LEAK.search(piece):
            out.append("\n" if piece.endswith("\n") else "")
        else:
            out.append(piece)
    text = "".join(out)
    for pat, rep in _HOME:
        text = pat.sub(rep, text)
    return text
