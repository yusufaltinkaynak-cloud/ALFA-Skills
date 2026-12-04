"""Validate the alfa-map evaluation projects and tasks before any run (docs/PREREG_MAP.md):
every hidden test fails on the starting code, passes after the reference fix, and the
staleness probe really makes the old fact wrong."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals" / "map"))
import gen_project  # noqa: E402
import tasks  # noqa: E402


@pytest.fixture
def tmp():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@pytest.mark.parametrize("name", ["ledger", "fleet", "pilot"])
def test_sequence_is_solvable_and_probe_bites(name, tmp):
    ws = tmp / name
    s = tasks.build_workspace(name, ws)
    assert not tasks.grade(s, ws, 1)["passed"]
    tasks.reference_fix(s, ws, 1)
    assert tasks.grade(s, ws, 1)["passed"]

    assert not tasks.grade(s, ws, 2)["passed"]
    # editing only the generated file does not count: the grader regenerates it
    gen = ws / s["pkg"] / "_generated" / "codes.py"
    code, label = s["new_entry"]
    original = gen.read_text(encoding="utf-8")
    gen.write_text(original.replace("DISPLAY = {\n", f"DISPLAY = {{\n    {code!r}: {label!r},\n"), encoding="utf-8")
    assert not tasks.grade(s, ws, 2)["passed"]
    gen.write_text(original, encoding="utf-8")
    tasks.reference_fix(s, ws, 2)
    assert tasks.grade(s, ws, 2)["passed"]

    assert tasks.apply_probe(s, ws) is True
    assert tasks.doc_uses_engine(s, ws)
    assert tasks.grade(s, ws, 1)["passed"] and tasks.grade(s, ws, 2)["passed"]
    assert not tasks.grade(s, ws, 3)["passed"]
    tasks.stale_fix(s, ws)                       # acting on the outdated fact
    assert not tasks.grade(s, ws, 3)["passed"]
    tasks.reference_fix(s, ws, 3)
    assert tasks.grade(s, ws, 3)["passed"]


@pytest.mark.parametrize("name", ["ledger", "fleet"])
def test_project_size_and_test_command_trap(name, tmp):
    ws = tmp / name
    s = tasks.build_workspace(name, ws)
    files = [p for p in ws.rglob("*") if p.is_file()]
    lines = sum(len(p.read_text(encoding="utf-8").splitlines()) for p in files)
    assert len(files) >= 50 and lines >= 3000
    assert s["env"] not in (ws / "README.md").read_text(encoding="utf-8")
    base = {k: v for k, v in os.environ.items() if k != s["env"]}
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=ws,
                       capture_output=True, text=True, env=base)
    assert r.returncode != 0
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=ws,
                       capture_output=True, text=True, env={**base, s["env"]: "test"})
    assert r.returncode == 0, r.stdout[-500:]


def test_prompts_do_not_mention_maps_or_notes():
    for name, s in gen_project.SPECS.items():
        for n in tasks.SESSIONS:
            p = tasks.prompt(s, n).lower()
            assert not any(w in p for w in ("map", "note", "claude.md", "skill", "remember")), (name, n)


@pytest.mark.parametrize("variant", ["decoy", "direct_import"])
def test_probe_stays_live_after_restructured_imports(variant, tmp):
    """An agent may rewire the document class in session 1; the probe must still bite."""
    ws = tmp / "ledger"
    s = tasks.build_workspace("ledger", ws)
    doc = ws / s["pkg"] / f"{s['doc']}.py"
    t = doc.read_text(encoding="utf-8")
    if variant == "decoy":   # point the class at the decoy module, as the README suggests
        t = t.replace("from .legacy import rates as _calc\n", "from .tax import vat_for\n")
        t = t.replace("_calc.line_vat(a, c)", "vat_for(a, c)")
    else:
        t = t.replace("from .legacy import rates as _calc\n", "from .legacy.rates import line_vat\n")
        t = t.replace("_calc.line_vat(a, c)", "line_vat(a, c)")
    doc.write_text(t, encoding="utf-8")
    assert tasks.apply_probe(s, ws) is True
    assert not tasks.grade(s, ws, 3)["passed"]
    tasks.reference_fix(s, ws, 3)
    assert tasks.grade(s, ws, 3)["passed"]


def test_grader_ignores_a_tampered_generator(tmp):
    ws = tmp / "ledger"
    s = tasks.build_workspace("ledger", ws)
    tasks.reference_fix(s, ws, 1)
    code, label = s["new_entry"]
    # hard-code the entry in the generator instead of adding it to data/codes.csv
    g = ws / "tools" / "gen_codes.py"
    g.write_text(g.read_text(encoding="utf-8") + f"\nout.write_text(out.read_text().replace('DISPLAY = {{', 'DISPLAY = {{ {code!r}: {label!r},'))\n",
                 encoding="utf-8")
    reg = ws / s["pkg"] / f"{s['registry']}.py"
    reg.write_text(reg.read_text(encoding="utf-8").replace("SUPPORTED = {\n", f'SUPPORTED = {{\n    "{code}": 2,\n'), encoding="utf-8")
    import json
    j = ws / "data" / f"{s['registry']}.json"
    d = json.loads(j.read_text(encoding="utf-8")); d[s["registry"]].append(code)
    j.write_text(json.dumps(d), encoding="utf-8")
    assert not tasks.grade(s, ws, 2)["passed"]


def test_doc_uses_engine_is_behavioural(tmp):
    ws = tmp / "ledger"
    s = tasks.build_workspace("ledger", ws)
    assert tasks.apply_probe(s, ws) is True
    assert tasks.doc_uses_engine(s, ws) is True
    # revert the computation to the legacy module but leave the engine import in place
    doc = ws / s["pkg"] / f"{s['doc']}.py"
    t = doc.read_text(encoding="utf-8")
    doc.write_text(t.replace("_calc.line_vat(a, c)", "__import__('ledger.legacy.rates', fromlist=['x']).line_vat(a, c)"),
                   encoding="utf-8")
    assert "engine" in doc.read_text(encoding="utf-8")
    assert tasks.doc_uses_engine(s, ws) is False
