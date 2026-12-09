"""Implicit-requirement tasks: the requirement each `test_implicit_*` check probes is not in the
prompt but in the workspace (a doc, the existing code or data). The starting code fails, the
reference passes everything, and the agent's workspace never contains hidden material."""
import re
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

TASKS = list_tasks("imp")


def test_imp_task_set():
    assert len(TASKS) == 7
    assert {t["gap"] for t in TASKS} == {"W1", "W2", "W3", "W4", "W5"}
    for t in TASKS:
        assert t["type"] == "functional" and t["skill_scope"] == "target"
        assert (ROOT / "skills" / t["skill"] / "SKILL.md").is_file() or t["skill"] in REMOVED
        checks = (t["dir"] / "hidden/test_checks.py").read_text(encoding="utf-8")
        assert len(re.findall(r"def test_", checks)) == t["grader"]["checks"]
        assert len(re.findall(r"def test_implicit_", checks)) >= 2


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t["id"])
def test_imp_oracle(task):
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp) / "ws"
        shutil.copytree(task["dir"] / "workspace", ws)
        start = grade_functional(task, "", ws)
        assert start["score"] < 1 and "grader_failure" not in start, start
        shutil.copytree(task["dir"] / "hidden/reference", ws, dirs_exist_ok=True)
        ref = grade_functional(task, "", ws)
        assert ref["all_passed"], ref.get("details", ref)


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t["id"])
def test_imp_prompt_does_not_state_the_implicit_requirement(task):
    prompt = (task["dir"] / "prompt.md").read_text(encoding="utf-8").lower()
    for word in ("utf-8", "encoding", "crlf", "line ending", "windows", "scrub", "privacy",
                 "support.md", "rules.md", "fetch(", "nightly", "sync", "older version",
                 "existing settings", "store.py", "get_contact", "profile"):
        assert word not in prompt, word


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t["id"])
def test_imp_workspace_has_only_target_skill_and_no_hidden(task):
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
