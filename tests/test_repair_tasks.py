"""Prove hidden checks reject broken fixtures and accept executable references."""
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals/harness"))
from common import list_tasks
from functional import grade_functional
from run import prepare_workspace
from run import capture
from report_repair import report


@pytest.mark.parametrize("task", list_tasks("repair"), ids=lambda t: t["id"])
def test_repair_oracle_and_original(task):
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp) / "workspace"
        shutil.copytree(task["dir"] / "workspace", ws)
        broken = grade_functional(task, "", ws)
        assert 0 <= broken["score"] < 1, broken
        shutil.copyfile(task["dir"] / "hidden/reference/solution.py", ws / "solution.py")
        fixed = grade_functional(task, "", ws)
        assert fixed["score"] == 1 and fixed["all_passed"], fixed
        # User edits to a protected spec must not make grading accept a new contract.
        (ws / "SPEC.md").write_text("Changed contract", encoding="utf-8")
        assert grade_functional(task, "", ws)["score"] == 0


def test_repair_scope_and_no_hidden_material():
    tasks = list_tasks("repair")
    assert len(tasks) == 6
    for task in tasks:
        with tempfile.TemporaryDirectory() as tmp:
            for arm in ("control", "skill"):
                ws = Path(tmp) / arm
                prepare_workspace(task, "claude", arm, ws)
                assert not (ws / "hidden").exists()
                found = list(ws.glob(".claude/skills/*/SKILL.md"))
                assert len(found) == (1 if arm == "skill" else 0)
                if found:
                    assert found[0].parent.name == task["skill"]
                assert "alfa" not in task["prompt"].lower()
                assert "skill" not in task["prompt"].lower()


def test_cli_timeout_returns_partial_output():
    with tempfile.TemporaryDirectory() as tmp:
        out, err, timed_out = capture(
            [sys.executable, "-u", "-c", "import time; print('started', flush=True); time.sleep(10)"],
            "", Path(tmp), 1,
        )
        assert timed_out and "started" in out and "timeout" in err


def test_report_keeps_unavailable_separate_and_rejects_duplicates():
    rows = [
        dict(model="m", task="t", arm="control", rep=1,
             grade=dict(score=1.0, all_passed=True, passed=7, total=7),
             input_tokens=10, output_tokens=5, wall_s=2),
        dict(model="m", task="t", arm="skill", rep=1,
             grade=dict(score=None, excluded="infrastructure_error")),
    ]
    result = report(rows)
    assert "| m | control | 1/1 | 1.000 | 15.0 | 2.0 | 0/1 | 0 |" in result
    assert "| m | skill | 0/0 | n/a | n/a | n/a | 0/0 | 1 |" in result
    with pytest.raises(ValueError, match="duplicate observation"):
        report(rows + [rows[0]])
