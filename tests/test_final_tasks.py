"""Sanity checks that every held-out final task is gradable by our graders (no model calls)."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals" / "harness"))

import common  # noqa: E402
import grade  # noqa: E402

FINAL = ROOT / "evals" / "tasks" / "final"
TASKS = common.list_tasks("final") if FINAL.exists() else []
FORBIDDEN = ("skill", "alfa", "checklist")


@pytest.mark.parametrize("t", TASKS, ids=[t["id"] for t in TASKS])
def test_prompt_is_blind(t):
    low = t["prompt"].lower()
    assert not any(w in low for w in FORBIDDEN)


@pytest.mark.parametrize("t", [t for t in TASKS if t["type"] == "findings"], ids=lambda t: t["id"])
def test_findings_ground_truth_perfect_score(t):
    gt = json.loads((t["dir"] / "hidden/ground_truth.json").read_text(encoding="utf-8"))
    for b in gt["bugs"]:
        assert (t["dir"] / "workspace" / b["file"]).exists(), b
    perfect = [{"file": b["file"], "line": b["lines"][0], "description": "x"} for b in gt["bugs"]]
    ans = "```json\n" + json.dumps({"findings": perfect}) + "\n```"
    g = grade.grade_findings(t, ans, t["dir"] / "workspace")
    assert g["recall"] == 1.0 and g["precision"] == 1.0, g


@pytest.mark.parametrize("t", [t for t in TASKS if t["type"] == "tests"], ids=lambda t: t["id"])
def test_tests_oracle_kills_all(t):
    with tempfile.TemporaryDirectory() as d:
        ws = Path(d)
        shutil.copytree(t["dir"] / "workspace", ws, dirs_exist_ok=True)
        (ws / "tests").mkdir(exist_ok=True)
        shutil.copy(t["dir"] / "hidden/oracle_test.py", ws / "tests/test_oracle.py")
        g = grade.grade_tests(t, "", ws)
    assert g["valid"] and g["kill_rate"] == 1.0, g


@pytest.mark.parametrize("t", [t for t in TASKS if t["type"] == "optimize"], ids=lambda t: t["id"])
def test_optimize_original_correct(t):
    with tempfile.TemporaryDirectory() as d:
        ws = Path(d)
        shutil.copytree(t["dir"] / "workspace", ws, dirs_exist_ok=True)
        g = grade.grade_optimize(t, "", ws)
    assert g["correct"], g


@pytest.mark.parametrize("t", [t for t in TASKS if t["type"] == "verdict"], ids=lambda t: t["id"])
def test_verdict_ground_truth_scores_full(t):
    gt = json.loads((t["dir"] / "hidden/ground_truth.json").read_text(encoding="utf-8"))
    ans = "```json\n" + json.dumps({"verdict": gt["verdict"], "key_factor": " ".join(gt.get("key_terms", []))}) + "\n```"
    assert grade.grade_verdict(t, ans, Path("."))["score"] == pytest.approx(1.0)


@pytest.mark.parametrize("t", [t for t in TASKS if t["type"] == "rubric"], ids=lambda t: t["id"])
def test_rubric_wellformed(t):
    r = json.loads((t["dir"] / "hidden/rubric.json").read_text(encoding="utf-8"))
    assert 6 <= len(r["items"]) <= 10 and len({i["id"] for i in r["items"]}) == len(r["items"])
