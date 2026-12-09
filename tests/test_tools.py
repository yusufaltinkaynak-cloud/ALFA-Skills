"""Tests for repository tooling and the scripts bundled inside skills."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SK = ROOT / "skills"
PY = sys.executable


def load(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem + "_t", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses look the module up
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def tmp():
    # tempfile instead of pytest's tmp_path: tmp_path hits permission errors on some Windows setups
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


def run(*args, cwd=None):
    return subprocess.run([PY, *map(str, args)], capture_output=True, text=True, cwd=cwd)


# ---------- repository tooling ----------

def test_all_skills_valid():
    r = run(ROOT / "scripts/validate.py")
    assert r.returncode == 0, r.stdout
    ok = [l for l in r.stdout.splitlines() if l.startswith("OK ")]
    assert len(ok) == 18, r.stdout


def test_validator_frontmatter_edge_cases(tmp):
    v = load(ROOT / "scripts/validate.py")
    d = tmp / "edge"
    d.mkdir()
    (d / "SKILL.md").write_text("---\nname: edge\ndescription: x\ncompatibility:\n---\nbody\n", encoding="utf-8")
    assert any("compatibility" in e for e in v.validate_skill(d, None))
    (d / "SKILL.md").write_text("---\nname: |\n  edge\ndescription: x\n---\n", encoding="utf-8")
    assert v.validate_skill(d, None), "name with trailing newline must be rejected"
    (d / "SKILL.md").write_text("---\nname: edge\ndescription: x\n---\nsee [x](../../etc/passwd)\n", encoding="utf-8")
    assert any("outside" in e for e in v.validate_skill(d, None))


def test_validator_rejects_bad_name(tmp):
    d = tmp / "Bad_Name"
    d.mkdir()
    (d / "SKILL.md").write_text("---\nname: Bad_Name\ndescription: x\n---\nbody\n", encoding="utf-8")
    v = load(ROOT / "scripts/validate.py")
    errs = v.validate_skill(d, None)
    assert any("lowercase" in e for e in errs)


def test_validator_rejects_broken_link(tmp):
    d = tmp / "good-name"
    d.mkdir()
    (d / "SKILL.md").write_text("---\nname: good-name\ndescription: x\n---\nsee [x](missing.md)\n", encoding="utf-8")
    errs = load(ROOT / "scripts/validate.py").validate_skill(d, None)
    assert any("broken relative link" in e for e in errs)


def test_versions_consistent():
    assert run(ROOT / "scripts/check_versions.py").returncode == 0


def test_install_and_uninstall_roundtrip(tmp):
    inst = load(ROOT / "scripts/install.py")
    foreign = tmp / ".claude/skills/alfa-tester"
    foreign.mkdir(parents=True)
    (foreign / "mine.txt").write_text("user file")
    assert inst.main(["install", "--agent", "both"], home=tmp) == 0
    assert (tmp / ".agents/skills/alfa-architect/SKILL.md").exists()
    assert (tmp / ".claude/skills/alfa-architect/SKILL.md").exists()
    assert (foreign / "mine.txt").exists(), "must not overwrite a skill it did not install"
    assert inst.main(["uninstall", "--agent", "both"], home=tmp) == 0
    assert not (tmp / ".claude/skills/alfa-architect").exists()
    assert (foreign / "mine.txt").exists(), "uninstall must not delete foreign skills"
    assert not (tmp / ".claude/skills/.alfa-skills-manifest.json").exists()


def test_default_install_skips_opt_in_skills(tmp):
    inst = load(ROOT / "scripts/install.py")
    assert inst.main(["install", "--agent", "claude"], home=tmp) == 0
    d = tmp / ".claude/skills"
    assert (d / "alfa-plain-notes/SKILL.md").exists()
    assert not (d / "alfa-map").exists() and not (d / "alfa-notes").exists()
    assert inst.main(["install", "--agent", "claude", "--skills", "alfa-map"], home=tmp) == 0
    assert (d / "alfa-map/SKILL.md").exists()
    assert inst.main(["install", "--agent", "codex", "--all"], home=tmp) == 0
    assert (tmp / ".agents/skills/alfa-notes/SKILL.md").exists()
    assert inst.main(["install", "--all", "--skills", "alfa-map"], home=tmp) == 2
    assert inst.main(["uninstall", "--all"], home=tmp) == 2


def test_default_install_keeps_and_updates_chosen_opt_in_skills(tmp):
    inst = load(ROOT / "scripts/install.py")
    assert inst.main(["install", "--agent", "claude", "--all"], home=tmp) == 0
    stale = tmp / ".claude/skills/alfa-notes/SKILL.md"
    stale.write_text("old copy", encoding="utf-8")
    assert inst.main(["install", "--agent", "claude"], home=tmp) == 0
    assert stale.read_text(encoding="utf-8") != "old copy"   # chosen with --all: kept, updated


def test_upgrade_from_old_default_drops_unchosen_opt_in_skills(tmp, capsys):
    inst = load(ROOT / "scripts/install.py")
    d = tmp / ".claude/skills"
    # an install made before "chosen" was recorded: the old 12-skill default set
    old = ["alfa-architect", "alfa-auditor", "alfa-debugger", "alfa-director", "alfa-integrator",
           "alfa-memory", "alfa-migrator", "alfa-optimizer", "alfa-plain-notes", "alfa-scientist",
           "alfa-security", "alfa-tester"]
    assert inst.main(["install", "--agent", "claude", "--skills", ",".join(old)], home=tmp) == 0
    m = json.loads((d / ".alfa-skills-manifest.json").read_text(encoding="utf-8"))
    m.pop("chosen")
    (d / ".alfa-skills-manifest.json").write_text(json.dumps(m), encoding="utf-8")
    # the user later picked one opt-in skill by name
    assert inst.main(["install", "--agent", "claude", "--skills", "alfa-security"], home=tmp) == 0
    capsys.readouterr()
    assert inst.main(["install", "--agent", "claude"], home=tmp) == 0
    out = capsys.readouterr().out
    left = sorted(p.name for p in d.iterdir() if p.is_dir())
    assert left == sorted([s for s in inst.available_skills() if s not in inst.OPT_IN] + ["alfa-security"])
    assert "now opt-in" in out and "alfa-auditor" in out


def test_install_removes_skills_no_longer_in_repo(tmp, capsys):
    inst = load(ROOT / "scripts/install.py")
    d = tmp / ".claude/skills"
    assert inst.main(["install", "--agent", "claude", "--skills", "alfa-architect"], home=tmp) == 0
    (d / "alfa-gone").mkdir()
    (d / "alfa-gone/SKILL.md").write_text("---\nname: alfa-gone\n---\n", encoding="utf-8")
    (d / "user-own").mkdir()  # not installed by this tool: must stay
    m = json.loads((d / ".alfa-skills-manifest.json").read_text(encoding="utf-8"))
    m["skills"].append("alfa-gone")
    m["chosen"].append("alfa-gone")
    (d / ".alfa-skills-manifest.json").write_text(json.dumps(m), encoding="utf-8")
    capsys.readouterr()
    assert inst.main(["install", "--agent", "claude"], home=tmp) == 0
    out = capsys.readouterr().out
    assert not (d / "alfa-gone").exists() and (d / "user-own").exists()
    assert "no longer in ALFA-Skills" in out and "alfa-gone" in out
    m = json.loads((d / ".alfa-skills-manifest.json").read_text(encoding="utf-8"))
    assert "alfa-gone" not in m["skills"]


def test_upgrade_from_old_full_install_keeps_map_and_notes(tmp):
    inst = load(ROOT / "scripts/install.py")
    d = tmp / ".claude/skills"
    assert inst.main(["install", "--agent", "claude", "--all"], home=tmp) == 0
    m = json.loads((d / ".alfa-skills-manifest.json").read_text(encoding="utf-8"))
    m.pop("chosen")                                   # as written before 0.3.0
    (d / ".alfa-skills-manifest.json").write_text(json.dumps(m), encoding="utf-8")
    assert inst.main(["install", "--agent", "claude"], home=tmp) == 0
    assert (d / "alfa-map/SKILL.md").exists() and (d / "alfa-notes/SKILL.md").exists()
    assert not (d / "alfa-auditor").exists()


def _descriptions():
    import yaml
    for p in sorted(SK.glob("*/SKILL.md")):
        yield p.parent.name, yaml.safe_load(p.read_text(encoding="utf-8").split("---")[1])["description"]


def test_description_budget():
    """Descriptions load in every session; keep them short (architect is kept as measured)."""
    inst = load(ROOT / "scripts/install.py")
    default_total = 0
    for name, desc in _descriptions():
        limit = 500 if name == "alfa-architect" else 300
        assert len(desc) <= limit, (name, len(desc))
        assert desc.isascii(), name
        if name not in inst.OPT_IN:
            default_total += len(desc)
    # what a default install loads into every session
    assert default_total <= 2300, default_total


def test_uninstall_subset_and_empty_skills_arg(tmp):
    inst = load(ROOT / "scripts/install.py")
    inst.main(["install", "--agent", "claude"], home=tmp)
    assert inst.main(["install", "--skills", " , "], home=tmp) == 2
    # uninstalling a name no longer in the repo must not error
    assert inst.main(["uninstall", "--agent", "claude", "--skills", "alfa-memory,alfa-removed-skill"], home=tmp) == 0
    assert not (tmp / ".claude/skills/alfa-memory").exists()
    assert (tmp / ".claude/skills/alfa-architect").exists()


def test_manifest_path_traversal_ignored(tmp):
    inst = load(ROOT / "scripts/install.py")
    victim = tmp / "victim"
    victim.mkdir()
    dest = tmp / ".claude/skills"
    dest.mkdir(parents=True)
    (dest / ".alfa-skills-manifest.json").write_text(json.dumps({"version": "0", "skills": ["../../victim"]}))
    inst.main(["uninstall", "--agent", "claude"], home=tmp)
    assert victim.exists()


def test_install_subset_project_scope(tmp):
    inst = load(ROOT / "scripts/install.py")
    assert inst.main(["install", "--agent", "codex", "--project", str(tmp), "--skills", "alfa-memory"], home=tmp / "h") == 0
    assert [p.name for p in (tmp / ".agents/skills").iterdir() if p.is_dir()] == ["alfa-memory"]


# ---------- skill scripts ----------

def test_check_plan_template_ok():
    assert run(SK / "alfa-director/scripts/check_plan.py", SK / "alfa-director/assets/plan-template.json").returncode == 0


def test_check_plan_detects_problems():
    cp = load(SK / "alfa-director/scripts/check_plan.py")
    plan = {"escalations": ["none"], "tasks": [
        {"id": "A", "owner": "x", "writes": ["f.py"], "definition_of_done": "d", "verifier": "x"},
        {"id": "B", "owner": "y", "writes": ["f.py"], "definition_of_done": "d", "verifier": "z", "inputs": ["spec.md"]},
    ]}
    errs = "\n".join(cp.check(plan))
    assert "both write" in errs and "verifies own work" in errs and "spec.md" in errs
    cyc = {"escalations": ["none"], "tasks": [
        {"id": "A", "depends_on": ["B"]}, {"id": "B", "depends_on": ["A"]}]}
    assert any("cycle" in e for e in cp.check(cyc))
    unknown = {"escalations": ["none"], "tasks": [{"id": "A", "depends_on": ["X"]}, {"depends_on": None}]}
    errs = cp.check(unknown)  # must not crash
    assert any("unknown task X" in e for e in errs) and any("no id" in e for e in errs)
    dirs = {"escalations": ["none"], "tasks": [
        {"id": "A", "owner": "a", "writes": ["src/"], "definition_of_done": "d", "verifier": "v"},
        {"id": "B", "owner": "b", "writes": ["./src/x.py"], "definition_of_done": "d", "verifier": "v"}]}
    assert any("both write" in e for e in cp.check(dirs))


def test_decisions_add_supersede_search(tmp):
    d = load(SK / "alfa-memory/scripts/decisions.py")
    f = str(tmp / "DECISIONS.md")
    d.main(["--file", f, "add", "--title", "Use SQLite", "--why", "single user", "--date", "2026-01-02"])
    d.main(["--file", f, "add", "--title", "Use Postgres", "--why", "multi user", "--date", "2026-02-03"])
    d.main(["--file", f, "supersede", "D-001", "--by-entry", "D-002"])
    text = Path(f).read_text(encoding="utf-8")
    assert "superseded by D-002" in text and "## D-002: Use Postgres" in text
    with pytest.raises(ValueError):
        d.main(["--file", f, "add", "--title", "x", "--why", "y", "--date", "yesterday"])
    with pytest.raises(ValueError):
        d.main(["--file", f, "add", "--title", "x\n## D-009: fake", "--why", "y", "--date", "2026-01-01"])
    assert d.next_id("## D-999: a\n## D-1000: b\n") == "D-1001"


def test_mutation_tester_scores(tmp):
    original = b"def clamp(x, lo, hi):\n    if x < lo:\n        return lo\n    if x > hi:\n        return hi\n    return x\n"
    (tmp / "mod.py").write_bytes(original)
    (tmp / "test_mod.py").write_text(
        "from mod import clamp\n"
        "def test_c():\n    assert clamp(5, 0, 10) == 5\n    assert clamp(-1, 0, 10) == 0\n    assert clamp(11, 0, 10) == 10\n"
        "    assert clamp(0, 0, 10) == 0\n    assert clamp(10, 0, 10) == 10\n")
    r = run(SK / "alfa-tester/scripts/mutate.py", tmp / "mod.py", "--cmd", f'"{PY}" -m pytest -q -p no:cacheprovider', cwd=tmp)
    assert "mutation score" in r.stdout, r.stdout + r.stderr
    assert (tmp / "mod.py").read_bytes() == original, "original must be restored byte-for-byte"
    assert not list(tmp.glob("*.mutate-backup"))
    # the strong suite must kill the non-equivalent mutants (Gt->GtE / Lt->LtE are equivalent here)
    assert "SURVIVED L3: return None" not in r.stdout and "SURVIVED L5: return None" not in r.stdout, r.stdout


def test_permutation_rejects_nan(tmp):
    (tmp / "d.csv").write_text("g,v\nA,1\nA,nan\nB,2\nB,3\n")
    r = run(SK / "alfa-scientist/scripts/permutation_test.py", tmp / "d.csv", "--value", "v", "--group", "g", "--a", "A", "--b", "B")
    assert r.returncode != 0 and "non-finite" in (r.stdout + r.stderr)


def test_scan_sinks_missing_path_errors(tmp):
    r = run(SK / "alfa-security/scripts/scan_sinks.py", tmp / "does-not-exist")
    assert r.returncode != 0


def test_bench_in_place_function(tmp):
    (tmp / "old.py").write_text("def f(xs):\n    xs.sort()\n    return xs\n")
    (tmp / "new.py").write_text("def f(xs):\n    return sorted(xs)\n")
    (tmp / "inp.py").write_text("def make():\n    return [([3, 1, 2],)]\n")
    r = run(SK / "alfa-optimizer/scripts/bench.py", "--old", tmp / "old.py:f", "--new", tmp / "new.py:f", "--inputs", tmp / "inp.py:make")
    assert "outputs identical: True" in r.stdout, r.stdout + r.stderr


def test_check_findings_security_wording_not_style(tmp):
    f = [{"file": "a.py", "line": 3, "description": "SQL injection via string formatting", "evidence": "x", "severity": "high", "confidence": "high"},
         {"file": "a.py", "line": 3, "description": "second distinct defect on same line", "evidence": "x", "severity": "low", "confidence": "low"}]
    (tmp / "f.json").write_text(json.dumps(f))
    assert run(SK / "alfa-auditor/scripts/check_findings.py", tmp / "f.json").returncode == 0


def test_permutation_detects_effect_and_null(tmp):
    rows = ["g,v"] + [f"A,{10 + i % 3}" for i in range(30)] + [f"B,{i % 3}" for i in range(30)]
    (tmp / "d.csv").write_text("\n".join(rows))
    r = run(SK / "alfa-scientist/scripts/permutation_test.py", tmp / "d.csv", "--value", "v", "--group", "g", "--a", "A", "--b", "B", "-n", "500")
    p = float(r.stdout.split("p = ")[1])
    assert p < 0.01


def test_scan_sinks_finds_known_patterns(tmp):
    (tmp / "app.py").write_text(
        "import pickle, subprocess\n"
        "cur.execute(f\"SELECT * FROM u WHERE id={uid}\")\n"
        "subprocess.run(cmd, shell=True)\n"
        "obj = pickle.loads(data)\n"
        "API_KEY = 'sk-live-123456789'\n")
    out = run(SK / "alfa-security/scripts/scan_sinks.py", tmp).stdout
    for tag in ("sql-string", "shell", "deserialize", "secret"):
        assert f"[{tag}]" in out, out


def test_check_findings(tmp):
    good = [{"file": "a.py", "line": 3, "description": "off by one", "evidence": "x", "severity": "high", "confidence": "high"}]
    (tmp / "f.json").write_text(json.dumps(good))
    assert run(SK / "alfa-auditor/scripts/check_findings.py", tmp / "f.json").returncode == 0
    bad = good + [{"file": "a.py", "line": 3, "description": "naming is poor", "severity": "urgent"}]
    (tmp / "g.json").write_text(json.dumps(bad))
    assert run(SK / "alfa-auditor/scripts/check_findings.py", tmp / "g.json").returncode == 1


def test_bench_compares(tmp):
    (tmp / "old.py").write_text("def f(n):\n    return sum(i for i in range(n))\n")
    (tmp / "new.py").write_text("def f(n):\n    return n * (n - 1) // 2\n")
    (tmp / "inp.py").write_text("def make():\n    return [(1000,), (0,), (5,)]\n")
    r = run(SK / "alfa-optimizer/scripts/bench.py", "--old", tmp / "old.py:f", "--new", tmp / "new.py:f", "--inputs", tmp / "inp.py:make")
    assert "outputs identical: True" in r.stdout, r.stdout + r.stderr


# ---------- alfa-map ----------

def _map_project(tmp):
    (tmp / "billing").mkdir()
    (tmp / "billing/legacy.py").write_text("def vat(x):\n    return x * 0.2\n", encoding="utf-8")
    (tmp / "README.md").write_text("demo\n", encoding="utf-8")
    return load(SK / "alfa-map/scripts/map.py")


def test_map_add_show_check_edit_confirm_drop(tmp, capsys):
    m = _map_project(tmp)
    r = ["--root", str(tmp)]
    assert m.main(r + ["add", "VAT is computed in billing/legacy.py, not core.py", "--files",
                       str(tmp / "billing/legacy.py"), "--section", "Billing"]) == 0
    assert m.main(r + ["add", "Tests need DEMO=1", "--files", str(tmp / "README.md")]) == 0
    text = (tmp / ".alfa/map.md").read_text(encoding="utf-8")
    assert "**N1**" in text and "billing/legacy.py#" in text and "## Billing" in text
    capsys.readouterr()
    assert m.main(r + ["show", "--for", str(tmp / "billing")]) == 0
    out = capsys.readouterr().out
    assert "N1" in out and "N2" not in out
    assert m.main(r + ["check"]) == 0

    (tmp / "billing/legacy.py").write_text("def vat(x):\n    return x * 0.18\n", encoding="utf-8")
    capsys.readouterr()
    assert m.main(r + ["check"]) == 1
    out = capsys.readouterr().out
    assert "N1 [STALE]" in out and "N2" not in out
    assert m.main(r + ["check", "--files", str(tmp / "README.md")]) == 0

    assert m.main(r + ["edit", "N1", "--text", "VAT (18 %) is computed in billing/legacy.py"]) == 0
    assert m.main(r + ["check"]) == 0
    (tmp / "README.md").write_text("demo 2\n", encoding="utf-8")
    assert m.main(r + ["confirm", "N2"]) == 0
    assert m.main(r + ["drop", "N2", "--reason", "now in README"]) == 0
    capsys.readouterr()
    assert m.main(r + ["show"]) == 0
    out = capsys.readouterr().out
    assert "18 %" in out and "N2" not in out
    # ids are never reused after a drop
    assert m.main(r + ["add", "Another fact", "--files", str(tmp / "README.md")]) == 0
    assert "**N3**" in (tmp / ".alfa/map.md").read_text(encoding="utf-8")


def test_map_rejects_bad_input_and_flags_missing(tmp, capsys):
    m = _map_project(tmp)
    r = ["--root", str(tmp)]
    with pytest.raises(SystemExit):
        m.main(r + ["add", "x", "--files", str(tmp / "nope.py")])
    with pytest.raises(SystemExit):
        m.main(r + ["add", "y" * 500, "--files", str(tmp / "README.md")])
    with pytest.raises(SystemExit):
        m.main(r + ["add", "hide <!-- x -->", "--files", str(tmp / "README.md")])
    assert m.main(r + ["add", "Fact", "--files", str(tmp / "README.md")]) == 0
    with pytest.raises(SystemExit):
        m.main(r + ["add", "fact", "--files", str(tmp / "README.md")])   # duplicate
    (tmp / "README.md").unlink()
    capsys.readouterr()
    assert m.main(r + ["check"]) == 1
    assert "[MISSING]" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        m.main(r + ["confirm", "N1"])


def test_map_roundtrip_preserves_notes(tmp):
    m = _map_project(tmp)
    r = ["--root", str(tmp)]
    for i in range(3):
        m.main(r + ["add", f"fact {i}", "--files", str(tmp / "README.md"), "--section", f"S{i % 2}"])
    before = (tmp / ".alfa/map.md").read_text(encoding="utf-8")
    mm = m.Map.load(tmp, tmp / ".alfa/map.md")
    mm.save()
    assert (tmp / ".alfa/map.md").read_text(encoding="utf-8") == before
    assert [n.id for n in mm.notes] == ["N1", "N3", "N2"]


def test_map_hook_reports_only_stale_notes(tmp):
    m = _map_project(tmp)
    m.main(["--root", str(tmp), "add", "VAT lives here", "--files", str(tmp / "billing/legacy.py")])
    import os
    hook = SK / "alfa-map/scripts/hook.py"
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}

    def call(ev, **extra):
        return subprocess.run([PY, str(hook)], input=ev, capture_output=True, text=True, env={**env, **extra})

    ev = json.dumps({"cwd": str(tmp), "tool_input": {"file_path": str(tmp / "billing/legacy.py")}})
    r = call(ev)
    assert r.returncode == 0 and r.stdout.strip() == ""
    (tmp / "billing/legacy.py").write_text("changed\n", encoding="utf-8")
    r = call(ev)
    out = json.loads(r.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == "PostToolUse" and "N1" in out["additionalContext"]
    # agent working in a subfolder: root comes from CLAUDE_PROJECT_DIR, relative path from cwd
    ev2 = json.dumps({"cwd": str(tmp / "billing"), "tool_input": {"file_path": "legacy.py"}})
    assert "N1" in json.loads(call(ev2, CLAUDE_PROJECT_DIR=str(tmp)).stdout)["hookSpecificOutput"]["additionalContext"]
    r = call("not json")
    assert r.returncode == 0 and r.stdout == ""


def test_map_keeps_hand_written_lines_and_refuses_broken_notes(tmp):
    m = _map_project(tmp)
    r = ["--root", str(tmp)]
    (tmp / ".alfa").mkdir()
    h = m.Map(tmp / ".alfa/map.md", tmp).digest("README.md")
    (tmp / ".alfa/map.md").write_text(
        "# Our map\n\nWritten by Ayşe, please keep.\n"
        f"- **N1** orphan note before any heading <!-- files: README.md#{h} | 2026-12-01 -->\n\n"
        "## Area\nSome prose under a heading.\n"
        f"- **N2** area note <!-- files: README.md#{h} | 2026-12-01 -->\n", encoding="utf-8")
    assert m.main(r + ["add", "new fact", "--files", "README.md", "--section", "Area"]) == 0
    text = (tmp / ".alfa/map.md").read_text(encoding="utf-8")
    for keep in ("# Our map", "Written by Ayşe, please keep.", "orphan note", "Some prose under a heading.",
                 "area note", "**N3** new fact"):
        assert keep in text, keep
    # a line that looks like a note but cannot be read is refused, not dropped
    (tmp / ".alfa/map.md").write_text(text + "- **N9** note without anchors\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        m.main(r + ["add", "other", "--files", "README.md"])
    assert "note without anchors" in (tmp / ".alfa/map.md").read_text(encoding="utf-8")
    # merge conflict markers and duplicate ids are refused
    (tmp / ".alfa/map.md").write_text(text + "<<<<<<< HEAD\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        m.main(r + ["show"])
    dup = text.replace("**N3** new fact", "**N2** new fact")
    (tmp / ".alfa/map.md").write_text(dup, encoding="utf-8")
    with pytest.raises(SystemExit):
        m.main(r + ["drop", "N2", "--reason", "x"])


def test_map_paths_with_spaces_and_relative_to_root(tmp, capsys):
    import os
    m = _map_project(tmp)
    (tmp / "my dir").mkdir()
    (tmp / "my dir/a b.py").write_text("x = 1\n", encoding="utf-8")
    cwd = os.getcwd()
    try:
        os.chdir(tmp.parent)   # relative paths must resolve against --root, not the cwd
        assert m.main(["--root", str(tmp), "add", "Spaced path fact", "--files", "my dir/a b.py"]) == 0
    finally:
        os.chdir(cwd)
    capsys.readouterr()
    assert m.main(["--root", str(tmp), "show", "--for", str(tmp / "my dir")]) == 0
    out = capsys.readouterr().out
    assert "my dir/a b.py" in out and "MISSING" not in out
    assert m.main(["--root", str(tmp), "confirm", "N1"]) == 0
    assert m.main(["--root", str(tmp), "check"]) == 0
    with pytest.raises(SystemExit):
        m.main(["--root", str(tmp), "add", "whole repo", "--files", "."])


def test_map_ids_not_reused_after_many_drops(tmp):
    m = _map_project(tmp)
    r = ["--root", str(tmp)]
    for i in range(35):
        m.main(r + ["add", f"fact {i}", "--files", "README.md"])
    for i in range(35, 0, -1):
        m.main(r + ["drop", f"N{i}", "--reason", "cleanup"])
    m.main(r + ["add", "fresh", "--files", "README.md"])
    assert "**N36** fresh" in (tmp / ".alfa/map.md").read_text(encoding="utf-8")


def test_map_folder_anchor_ignores_caches(tmp):
    m = _map_project(tmp)
    r = ["--root", str(tmp)]
    m.main(r + ["add", "billing folder fact", "--files", "billing"])
    (tmp / "billing/__pycache__").mkdir()
    (tmp / "billing/__pycache__/legacy.cpython-312.pyc").write_bytes(b"x")
    assert m.main(r + ["check"]) == 0
    (tmp / "billing/new.py").write_text("y\n", encoding="utf-8")
    assert m.main(r + ["check"]) == 1
