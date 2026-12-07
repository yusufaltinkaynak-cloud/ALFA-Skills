"""alfa-ultimate and the Antigravity harness path (docs/PREREG_ULTIMATE.md)."""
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

SCAN = ROOT / "skills/alfa-ultimate/scripts/scan.py"


def test_skill_override_installs_only_that_skill():
    task = list_tasks("repair")[0]
    with tempfile.TemporaryDirectory() as tmp:
        for arm, want in (("control", []), ("skill", ["alfa-ultimate"])):
            ws = Path(tmp) / arm
            prepare_workspace(task, "antigravity", arm, ws, only="alfa-ultimate")
            assert sorted(p.parent.name for p in ws.rglob("SKILL.md")) == want
            if want:
                assert (ws / ".agents/skills/alfa-ultimate/scripts/scan.py").is_file()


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


def run_scan(root):
    p = subprocess.run([sys.executable, str(SCAN), str(root)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    assert p.returncode == 0, p.stderr
    return p.stdout


def test_scan_finds_rules_helpers_and_platform():
    out = run_scan(ROOT / "evals/tasks/imp/imp-redact-logging/workspace")
    assert "SUPPORT.md" in out and "must never contain" in out and "scrub()" in out
    out = run_scan(ROOT / "evals/tasks/imp/imp-portable-script/workspace")
    assert "eol=lf" in out and "Windows" in out
    out = run_scan(ROOT / "evals/tasks/imp/imp-secondlook-language/workspace")
    assert "1.0.0" in out


def test_scan_is_capped_and_skips_agent_dirs():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / ".agents/skills/x").mkdir(parents=True)
        (root / ".agents/skills/x/SKILL.md").write_text("you must never do this\n", encoding="utf-8")
        (root / "README.md").write_text("\n".join(f"rule {i}: you must do {i}" for i in range(500)),
                                        encoding="utf-8")
        out = run_scan(root)
        assert "SKILL.md" not in out
        assert len(out.splitlines()) < 130


def test_scan_survives_legacy_console_and_caps_every_section():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "docs").mkdir()
        for i in range(300):
            (root / "docs" / f"d{i}.md").write_text("plain" + chr(10), encoding="utf-8")
        (root / "README.md").write_text("You must keep " + chr(0x2192) + " and " + chr(0x2212) + " here" + chr(10),
                                        encoding="utf-8")
        (root / "bad.md").write_bytes(b"you must " + bytes([0xFF, 0xFE]) + b" not" + bytes([10]))
        import os
        env = {**os.environ, "PYTHONIOENCODING": "cp1254"}
        p = subprocess.run([sys.executable, str(SCAN), str(root)], capture_output=True, env=env, timeout=60)
        assert p.returncode == 0, p.stderr
        out = p.stdout.decode("cp1254")
        assert len(out.splitlines()) <= 125 and "more lines not shown" in out
