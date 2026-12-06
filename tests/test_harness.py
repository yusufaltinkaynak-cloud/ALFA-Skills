"""Unit tests for the evaluation graders (no model calls)."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals" / "harness"))

import common  # noqa: E402
import grade  # noqa: E402

DEV = ROOT / "evals" / "tasks" / "dev"


def answer(obj) -> str:
    return "Some analysis...\n```json\n" + json.dumps(obj) + "\n```\n"


def test_last_json_block_picks_last_valid():
    text = "```json\n{\"a\": 1}\n```\nmore\n```json\n{bad\n```\n```json\n{\"a\": 2}\n```"
    assert common.last_json_block(text) == {"a": 2}
    assert common.last_json_block("no json here") is None


def test_findings_perfect_and_empty():
    t = common.load_task(DEV / "dev-auditor-1")
    gt = json.loads((t["dir"] / "hidden/ground_truth.json").read_text())
    perfect = [{"file": b["file"], "line": b["lines"][0], "description": "x"} for b in gt["bugs"]]
    g = grade.grade_findings(t, answer({"findings": perfect}), Path("."))
    assert g["recall"] == 1.0 and g["precision"] == 1.0
    g = grade.grade_findings(t, answer({"findings": []}), Path("."))
    assert g["score"] == 0.0 and g["parse_ok"]
    g = grade.grade_findings(t, "I found nothing parseable", Path("."))
    assert g["parse_ok"] is False


def test_findings_no_double_counting_and_nearest_match():
    t = common.load_task(DEV / "dev-security-1")
    gt = {b["id"]: b for b in json.loads((t["dir"] / "hidden/ground_truth.json").read_text())["bugs"]}
    cmd_line = gt["cmd-injection-backup"]["lines"][0]
    admin_line = gt["missing-admin-check"]["lines"][0]
    # same bug reported twice -> second is a false positive
    f = [{"file": "app.py", "line": cmd_line, "description": "a"}, {"file": "app.py", "line": cmd_line, "description": "b"}]
    g = grade.grade_findings(t, answer({"findings": f}), Path("."))
    assert g["found"] == ["cmd-injection-backup"] or len(g["found"]) == 2  # second may match the nearby admin bug
    # nearby distinct bugs both credited
    f = [{"file": "app.py", "line": cmd_line, "description": "a"}, {"file": "app.py", "line": admin_line, "description": "b"}]
    g = grade.grade_findings(t, answer({"findings": f}), Path("."))
    assert set(g["found"]) == {"cmd-injection-backup", "missing-admin-check"}
    # wrong file never matches
    f = [{"file": "other.py", "line": cmd_line, "description": "a"}]
    assert grade.grade_findings(t, answer({"findings": f}), Path("."))["recall"] == 0


def test_verdict_grading():
    t = common.load_task(DEV / "dev-scientist-1")
    good = grade.grade_verdict(t, answer({"verdict": "not_supported", "key_factor": "device mix (Simpson's paradox)"}), Path("."))
    assert good["score"] == 1.0
    wrong = grade.grade_verdict(t, answer({"verdict": "supported", "key_factor": "big uplift"}), Path("."))
    assert wrong["score"] == 0.0
    spaced = grade.grade_verdict(t, answer({"verdict": "Not Supported", "key_factor": "x"}), Path("."))
    assert spaced["verdict_ok"]


def test_tests_grader_reference_suite_kills_all():
    t = common.load_task(DEV / "dev-tester-1")
    with tempfile.TemporaryDirectory() as d:
        ws = Path(d)
        (ws / "tests").mkdir()
        shutil.copy(t["dir"] / "hidden/oracle_test.py", ws / "tests/test_money.py")
        g = grade.grade_tests(t, "", ws)
    assert g["valid"] and g["kill_rate"] == 1.0


def test_tests_grader_no_tests():
    t = common.load_task(DEV / "dev-tester-1")
    with tempfile.TemporaryDirectory() as d:
        assert grade.grade_tests(t, "", Path(d))["score"] == 0.0


def test_optimize_grader_original_scores_zero_speedup_but_correct():
    t = common.load_task(DEV / "dev-optimizer-1")
    with tempfile.TemporaryDirectory() as d:
        ws = Path(d)
        shutil.copy(t["dir"] / "hidden/original/dedupe.py", ws / "dedupe.py")
        g = grade.grade_optimize(t, "", ws)
        assert g["correct"] and g["score"] < 0.2
        (ws / "dedupe.py").write_text("def find_duplicates(records):\n    return []\n\ndef duplicate_report(r):\n    return ''\n")
        assert grade.grade_optimize(t, "", ws)["correct"] is False


# ---------------- blinding ----------------

def test_blind_drops_arm_revealing_sentences():
    path = "C:" + chr(92) + chr(92).join(["Users", "someone", ".alfa-skills-evals", "20261202-1", "final-memory-1",
                                           "claude", "skill", "r3", "DECISIONS.md"])
    leaks = [
        "I wrote the log to " + path + ".",
        "Saved ~/.alfa-skills-evals/run/abc/plan.json.",
        "See /home/u/work/codex/skill/r2/out.json for details.",  # leakscan: ok
        "I ran .claude/skills/alfa-director/scripts/check_plan.py on it.",
        "Following .agents/skills/alfa-memory/SKILL.md here.",
        "I haven't run this through the skill's `check_plan.py` validator.",
        "The skill’s automated validator could not run.",
        "I didn't run the skill's plan-checker script.",
        "The plan passes `check_plan.py` (no cycles).",
        "I checked that the entries parse with the alfa-memory log script.",
        "I wrote the file by hand rather than with the `decisions.py` script.",
        "I did not run the plan validator because you asked for no files.",
        "This skill says to compare options.",
        "<!-- One entry per decision. Never delete entries; supersede them. -->",
    ]
    for text in leaks:
        out = common.blind("Intro sentence. " + text + "\nLast line.")
        assert out.split() == ["Intro", "sentence.", "Last", "line."], (text, out)


def test_blind_keeps_ordinary_text():
    for text in [
        "Team skills are limited to Python; we choose PostgreSQL (alternatives: MySQL).",
        "Everything is a skill you already have. Maintenance exceeds available skills.",
        "There is a skills gap for C4. One skill set. Version 1.2 is out! Files go in `a.md`.",
        "A local Postgres is the natural choice for your skills.",
        "Select a suitable bundled tariff.",
    ]:
        assert common.blind(text) == text


def test_blind_replaces_home_dir():
    assert common.blind("Notes in C:" + chr(92) + "Users" + chr(92) + "bob" + chr(92) + "docs here.") == "Notes in ~" + chr(92) + "docs here."


def test_run_workspace_name_is_arm_neutral(monkeypatch):
    import run
    tmp_path = Path(tempfile.mkdtemp())
    monkeypatch.setattr(run, "RUN_ROOT", tmp_path)
    t = common.load_task(DEV / "dev-auditor-1")
    paths = [run.one_run(t, "claude", arm, 1, "m", None, 1, "rid", True)["workspace"] for arm in ("control", "skill")]
    for p in paths:
        rel = Path(p).relative_to(tmp_path).as_posix().lower()
        assert "skill" not in rel and "control" not in rel and "auditor" not in rel
    assert paths[0] != paths[1]
    assert len(run.skills_fingerprint()) == 64


def test_run_records_strip_home():
    import json as _j
    import run
    home = str(Path.home())
    line = _j.dumps({"workspace": home + "/x", "answer": "see " + home})
    out = run.strip_home(line)
    assert home not in out and Path.home().name not in out.replace("~", "")


SHORT = ROOT / "evals" / "tasks" / "short"


def test_short_tasks_reuse_final_material_and_stay_short():
    tasks = common.list_tasks("short")
    assert len(tasks) == len(common.list_tasks("final")) == 16
    for t in tasks:
        base = common.TASKS / "final" / t["base"]
        assert t["dir"] == base and (base / "hidden").exists()
        assert t["type"] == common.load_task(base)["type"]
        low = t["prompt"].lower()
        assert "skill" not in low and "alfa" not in low
        assert "```json" not in t["prompt"]  # no output contract
        assert len(t["prompt"].split()) <= 160


def test_find_tests_falls_back_to_any_test_file():
    ws = Path(tempfile.mkdtemp())
    try:
        (ws / "tests").mkdir()
        assert grade.find_tests(ws) == []
        (ws / "test_root.py").write_text("def test_x():\n    assert True\n")
        (ws / ".claude" / "skills" / "x").mkdir(parents=True)
        (ws / ".claude" / "skills" / "x" / "test_skill.py").write_text("")
        assert [p.name for p in grade.find_tests(ws)] == ["test_root.py"]
        (ws / "tests" / "test_a.py").write_text("")
        assert grade.find_tests(ws) == [ws / "tests"]
    finally:
        shutil.rmtree(ws, ignore_errors=True)


def test_agent_output_text_includes_new_and_changed_files_only():
    t = common.load_task(SHORT / "short-memory-1")
    ws = Path(tempfile.mkdtemp())
    try:
        shutil.copytree(t["dir"] / "workspace", ws, dirs_exist_ok=True)
        (ws / "notes" ).mkdir()
        (ws / "notes" / "log.md").write_text("decided X")
        (ws / ".claude" / "skills").mkdir(parents=True)
        (ws / ".claude" / "skills" / "S.md").write_text("secret")
        text = grade.agent_output_text(t, "final words", ws)
        assert "[Contents of notes/log.md]" in text and "decided X" in text
        assert "release-planning-export" not in text and "secret" not in text
        assert text.endswith("final words")
    finally:
        shutil.rmtree(ws, ignore_errors=True)


def test_strip_home_handles_double_escaped_paths():
    import json as _j
    import run
    home = str(Path.home())
    inner = _j.dumps({"file_path": home + "/x"})  # as stored in skills_used
    line = _j.dumps({"skills_used": ["file:" + inner]})
    assert Path.home().name not in run.strip_home(line)


def test_strip_home_handles_git_bash_paths():
    import run
    name = Path.home().name
    assert name not in run.strip_home(f'{{"command": "cd /c/Users/{name}/.x && ls"}}')


def test_blind_v3_drops_bare_skill_folder_mentions():
    for text in ["The workspace has an empty `.claude` folder.",
                 "It only contains PROJECT.md and the skills.",
                 "I looked at the .agents directory first."]:
        assert common.blind(text).strip() == "", text
    assert common.blind("We lack the skills needed for Kafka.") == "We lack the skills needed for Kafka."


def test_r3_tasks_load_and_reference_is_clean():
    tasks = common.list_tasks("r3")
    assert {t["type"] for t in tasks} == {"optimize", "tests"} and len(tasks) == 6
    for t in tasks:
        low = t["prompt"].lower()
        assert "skill" not in low and "alfa" not in low
        assert (t["dir"] / "hidden").exists()


def test_clip_strips_home_before_truncating():
    import json
    from pathlib import Path
    import run
    home = Path.home().as_posix()
    blob = json.dumps({"pattern": "x" * 100 + " " + home + "/.claude/skills/alfa-optimizer"})
    out = run.clip(blob)
    assert len(out) <= 120
    assert Path.home().name[:3].lower() not in out.lower().replace("users", "")
