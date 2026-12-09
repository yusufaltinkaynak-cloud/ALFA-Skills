"""Antigravity harness path and the alfa-ultimate analysis (docs/PREREG_ULTIMATE.md). The skill itself was removed."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals/harness"))
from common import list_tasks  # noqa: E402
import analyze_ultimate as au  # noqa: E402
import pytest  # noqa: E402
from run import AGY_DENY_NON_PYTHON, RUN_ROOT, agy_settings, outside_paths, prepare_workspace  # noqa: E402



def test_skill_override_installs_only_that_skill():
    task = list_tasks("repair")[0]
    with tempfile.TemporaryDirectory() as tmp:
        for arm, want in (("control", []), ("skill", ["alfa-portable"])):
            ws = Path(tmp) / arm
            prepare_workspace(task, "antigravity", arm, ws, only="alfa-portable")
            assert sorted(p.parent.name for p in ws.rglob("SKILL.md")) == want
            if want:
                assert (ws / ".agents/skills/alfa-portable/scripts/portcheck.py").is_file()


def test_unknown_skill_override_is_refused():
    task = list_tasks("repair")[0]
    with tempfile.TemporaryDirectory() as tmp:
        with pytest.raises(ValueError):
            prepare_workspace(task, "antigravity", "skill", Path(tmp) / "w", only="alfa-ultimat")


def test_agy_settings_deny_neighbours_and_non_python():
    ws = RUN_ROOT / "run-x" / "ws-x"
    s = json.loads(agy_settings(ws))
    assert s["useG1Credits"] is False
    allow, deny = s["permissions"]["allow"], s["permissions"]["deny"]
    assert not any(a.endswith("(*)") for a in allow)
    assert {"read_url(*)", "execute_url(*)", "mcp(*)", AGY_DENY_NON_PYTHON} <= set(deny)
    home = Path.home().resolve()
    for name in ("Documents", ".gemini"):
        if (home / name).exists():
            assert f"read_file({home / name})" in deny and f"write_file({home / name})" in deny
    assert not any(str(ws.resolve()) in d or d.endswith(f"({RUN_ROOT.resolve()})") for d in deny)


def test_non_python_deny_regex():
    import re
    rx = re.compile(AGY_DENY_NON_PYTHON[len("command(regex:"):-1])
    for cmd in ("whoami", "Get-ChildItem -Force", "py x.py", "pythonw x", "python3 x", "dir", "p"):
        assert rx.fullmatch(cmd), cmd
    for cmd in ("python", "python -m pytest -q", 'python -c "print(1)"'):
        assert not rx.fullmatch(cmd), cmd


def test_outside_paths():
    ws = RUN_ROOT / "r" / "aaaa"
    me = json.dumps({"Path": str(ws.resolve() / "x.py")})
    other = json.dumps({"Path": str((RUN_ROOT / "r" / "bbbb" / "x.py").resolve())})
    assert not outside_paths(me, ws)
    assert outside_paths(other, ws)
    assert outside_paths(other.replace("\\\\", "/"), ws)


def rec(task, arm, score, rep=0, model=au.GEMINI, **kw):
    r = {"agent": "antigravity", "run_id": "r1", "task": task, "arm": arm, "rep": rep, "model": model,
         "skill_override": au.SKILL, "repo_commit": "c", "skills_sha256": "h",
         "grade": {"score": score}, **kw}
    return json.dumps(r)


def analyze(lines, capsys):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "g.jsonl"
        p.write_text(chr(10).join(lines), encoding="utf-8")
        code = au.main([str(p)])
    return code, capsys.readouterr().out


def test_analysis_primary_is_repair_only(capsys):
    lines = ([rec(f"repair-{i}", "control", 0.5) for i in range(6)]
             + [rec(f"repair-{i}", "skill", 1.0) for i in range(6)]
             + [rec("gap-a", "control", 1.0), rec("gap-a", "skill", 0.0)])
    code, out = analyze(lines, capsys)
    assert code == 0
    assert "PRIMARY (repair tasks)" in out and "p = 0.0156 over 6 tasks -> SUPPORTED" in out


def test_analysis_stops_on_mixed_commit_or_duplicate(capsys):
    a = [rec("repair-1", "control", 1.0), rec("repair-1", "skill", 1.0, repo_commit="other")]
    assert analyze(a, capsys)[0] == 2
    b = [rec("repair-1", "control", 1.0), rec("repair-1", "control", 1.0)]
    assert analyze(b, capsys)[0] == 2


def test_analysis_drops_other_models_and_contaminated_control(capsys):
    lines = [rec("repair-1", "control", 0.0, skills_used=["read_file:x"]),
             rec("repair-1", "control", 0.0, rep=1, model="gemini-4-neon-low"),
             rec("repair-1", "skill", 1.0)]
    code, out = analyze(lines, capsys)
    assert "1 left out" in out and "control touched a skill" in out
    assert "no tasks with both arms valid" in out

