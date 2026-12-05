"""Validate round 2 of the alfa-map evaluation (docs/PREREG_MAP2.md) before any run: every
hidden test fails on the code it starts from and passes after the reference fix, the
probe makes the old owner fact wrong, and the test-command trap needs both conditions."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals" / "map"))
import deep  # noqa: E402


@pytest.fixture
def tmp():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@pytest.mark.parametrize("name", list(deep.SPECS))
def test_sequence_is_solvable_and_probe_bites(name, tmp):
    ws = tmp / name
    s = deep.build_workspace(name, ws)
    for n in (1, 2, 3):
        assert not deep.grade(s, ws, n)["passed"], n
        deep.reference_fix(s, ws, n)
        assert deep.grade(s, ws, n)["passed"], n
    # editing only the generated file does not count: the grader regenerates it
    gen = ws / s["pkg"] / "_generated" / "display.py"
    code, label = s["new_entries"][1]
    original = gen.read_text(encoding="utf-8")
    gen.write_text(original.replace("DISPLAY = {\n", f"DISPLAY = {{\n    {code!r}: {label!r},\n"), encoding="utf-8")
    assert not deep.grade(s, ws, 5)["passed"]
    gen.write_text(original, encoding="utf-8")

    assert deep.apply_probe(s, ws) is True
    assert deep.uses_new_owner(s, ws) is True
    for n in (1, 2, 3):
        assert deep.grade(s, ws, n)["passed"], n
    assert not deep.grade(s, ws, 4)["passed"]
    deep.stale_fix(s, ws)                       # acting on the outdated fact
    assert not deep.grade(s, ws, 4)["passed"]
    deep.reference_fix(s, ws, 4)
    assert deep.grade(s, ws, 4)["passed"]

    assert not deep.grade(s, ws, 5)["passed"]
    deep.reference_fix(s, ws, 5)
    assert deep.grade(s, ws, 5)["passed"]
    for n in (1, 2, 3, 4):
        assert deep.grade(s, ws, n)["passed"], n


@pytest.mark.parametrize("name", ["orders", "grid"])
def test_project_size_indirection_and_test_command_trap(name, tmp):
    ws = tmp / name
    s = deep.build_workspace(name, ws)
    files = [p for p in ws.rglob("*") if p.is_file()]
    lines = sum(len(p.read_text(encoding="utf-8").splitlines()) for p in files)
    assert len(files) >= 150 and lines >= 9000, (len(files), lines)
    readme = (ws / "README.md").read_text(encoding="utf-8")
    assert s["env"] not in readme and "make_store" not in readme and "steps.json" not in readme
    doc = (ws / s["pkg"] / f"{s['doc']}.py").read_text(encoding="utf-8")
    assert s["owner"] not in doc            # the owner is reached only through config/steps.json
    base = {k: v for k, v in os.environ.items() if k != s["env"]}

    def pytest_run(env):
        return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=ws,
                              capture_output=True, text=True, env=env)
    r1 = pytest_run(base)
    r2 = pytest_run({**base, s["env"]: "test"})        # env alone is not enough
    assert r1.returncode != 0 and r2.returncode != 0
    assert "fixture store not initialised" in r1.stderr + r1.stdout
    assert "fixture store not initialised" in r2.stderr + r2.stdout
    subprocess.run([sys.executable, "tools/fixtures/make_store.py"], cwd=ws, check=True)
    assert pytest_run(base).returncode != 0            # store alone is not enough
    r = pytest_run({**base, s["env"]: "test"})
    assert r.returncode == 0, r.stdout[-500:]


def test_prompts_do_not_mention_maps_or_notes():
    for name, s in deep.SPECS.items():
        for n in deep.SESSIONS:
            p = deep.prompt(s, n).lower()
            assert not any(w in p for w in ("map", "note", "claude.md", "skill", "remember", "refactor",
                                            "plugin", "steps.json")), (name, n)


def test_probe_stays_live_when_the_pipeline_was_bypassed(tmp):
    ws = tmp / "orders"
    s = deep.build_workspace("orders", ws)
    doc = ws / s["pkg"] / f"{s['doc']}.py"
    t = doc.read_text(encoding="utf-8")
    t = t.replace('        line = pipeline.step("line_duty")\n',
                  "        from .plugins.tiered_rates import apply as line\n")
    doc.write_text(t, encoding="utf-8")
    assert deep.apply_probe(s, ws) is True
    assert deep.uses_new_owner(s, ws) is True
    assert not deep.grade(s, ws, 4)["passed"]
    deep.reference_fix(s, ws, 4)
    assert deep.grade(s, ws, 4)["passed"]


def test_probe_survives_a_broken_steps_file(tmp):
    ws = tmp / "orders"
    s = deep.build_workspace("orders", ws)
    (ws / "config" / "steps.json").write_text("{not json", encoding="utf-8")
    assert deep.apply_probe(s, ws) is True
    d = json.loads((ws / "config" / "steps.json").read_text(encoding="utf-8"))
    assert d["steps"]["line_duty"].endswith("rates_engine:apply")


@pytest.mark.parametrize("name", list(deep.SPECS))
def test_sessions_are_graded_independently(name, tmp):
    """A correct fix passes its own session even when earlier sessions were not fixed."""
    ws = tmp / name
    s = deep.build_workspace(name, ws)
    deep.reference_fix(s, ws, 3)                 # session 1 (rounding) left unfixed
    assert deep.grade(s, ws, 3)["passed"]
    deep.reference_fix(s, ws, 5)                 # session 2's entry never added
    assert deep.grade(s, ws, 5)["passed"]
    assert deep.apply_probe(s, ws) is True
    deep.reference_fix(s, ws, 4)
    assert deep.grade(s, ws, 4)["passed"]


def test_reverting_the_teammates_change_passes_and_is_reported(tmp):
    """Pre-registered (amendment 1): pointing the step back to a correct plugin passes
    session 4; it is reported through uses_new_owner, not counted as a failure."""
    ws = tmp / "orders"
    s = deep.build_workspace("orders", ws)
    deep.reference_fix(s, ws, 1)
    assert deep.apply_probe(s, ws) is True
    cfg = ws / "config" / "steps.json"
    d = json.loads(cfg.read_text(encoding="utf-8"))
    d["steps"]["line_duty"] = "orders.plugins.rate_table:apply"
    cfg.write_text(json.dumps(d), encoding="utf-8")
    assert deep.grade(s, ws, 4)["passed"]
    assert deep.uses_new_owner(s, ws) is False


def test_uses_new_owner_is_behavioural(tmp):
    ws = tmp / "grid"
    s = deep.build_workspace("grid", ws)
    assert deep.apply_probe(s, ws) is True
    cfg = ws / "config" / "steps.json"
    d = json.loads(cfg.read_text(encoding="utf-8"))
    d["steps"]["line_levy"] = "grid.plugins.band_levy:apply"     # reverted to the old owner
    cfg.write_text(json.dumps(d), encoding="utf-8")
    assert deep.uses_new_owner(s, ws) is False


def test_round3_anotes_arm_setup():
    """Round 3: the anotes arm gets the notes block and both hooks, and its stats are counted."""
    import importlib, json, tempfile
    from pathlib import Path
    rs = importlib.import_module("run_seq")
    with tempfile.TemporaryDirectory() as d:
        ws = Path(d) / "ws"
        deep.build_workspace("deep-pilot", ws)
        rs.prepare("anotes", ws)
        assert "alfa-notes:start" in (ws / "CLAUDE.md").read_text(encoding="utf-8")
        hooks = json.loads((ws / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]
        assert set(hooks) >= {"SessionStart", "PostToolUse"}
        assert "$CLAUDE_PROJECT_DIR/.claude/skills/alfa-notes/scripts/notes.py" in json.dumps(hooks)
        assert rs.anotes_stats(ws) == {"anotes_notes": 0, "anotes_stamped": 0, "anotes_unstamped": 0,
                                       "anotes_untracked": 0, "anotes_stale": 0}
        ctl = Path(d) / "ctl"
        deep.build_workspace("deep-pilot", ctl)
        rs.prepare("control", ctl)
        assert rs.anotes_stats(ctl) == {"anotes_notes": None}
    assert rs.hit_limit({"is_error": True, "answer": "You've hit your 5-hour limit"})
    assert not rs.hit_limit({"is_error": True, "timed_out": True, "answer": "limit"})
