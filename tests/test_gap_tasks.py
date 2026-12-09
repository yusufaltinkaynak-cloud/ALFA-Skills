"""Gap tasks: the starting code fails the hidden checks, the reference passes them all, and
the agent's workspace never contains hidden material."""
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals/harness"))
from common import list_tasks  # noqa: E402
from functional import grade_functional  # noqa: E402
from run import prepare_workspace  # noqa: E402

# Skills removed after their evaluation; their tasks stay for the record but cannot run a skill arm.
REMOVED = {"alfa-redact"}

TASKS = list_tasks("gap")


def test_gap_task_set():
    assert len(TASKS) == 7
    assert {t["gap"] for t in TASKS} == {"W1", "W2", "W3", "W4", "W5"}
    for t in TASKS:
        assert t["type"] == "functional" and t["skill_scope"] == "target"
        assert (ROOT / "skills" / t["skill"] / "SKILL.md").is_file() or t["skill"] in REMOVED


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t["id"])
def test_gap_oracle(task):
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp) / "ws"
        shutil.copytree(task["dir"] / "workspace", ws)
        start = grade_functional(task, "", ws)
        assert start["score"] < 1 and "grader_failure" not in start, start
        shutil.copytree(task["dir"] / "hidden/reference", ws, dirs_exist_ok=True)
        ref = grade_functional(task, "", ws)
        assert ref["all_passed"], ref.get("details", ref)


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t["id"])
def test_gap_workspace_has_only_target_skill_and_no_hidden(task):
    with tempfile.TemporaryDirectory() as tmp:
        for arm in ("control", "skill"):
            ws = Path(tmp) / arm
            if arm == "skill" and task["skill"] in REMOVED:
                with pytest.raises(ValueError, match="removed"):
                    prepare_workspace(task, "claude", arm, ws)
                continue
            prepare_workspace(task, "claude", arm, ws)
            names = {p.name for p in ws.rglob("*")}
            assert "test_checks.py" not in names and "reference" not in names
            skills = sorted(p.parent.name for p in ws.rglob("SKILL.md"))
            assert skills == ([] if arm == "control" else [task["skill"]])
