"""Tests for skills/alfa-plain-notes/scripts/plain_notes.py."""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "alfa-plain-notes" / "scripts" / "plain_notes.py"
PY = sys.executable
# sha256 of NOTES_MD as measured in rounds 1-3 (same text at 9ef2159, 3dbfee3, c69cd1c)
MEASURED_SHA256 = "130284f3f16a948a6c2d39de035efa2fc1d6294a7263a146ce60ec22670e9aa4"
BOM = b"\xef\xbb\xbf"


def run(*args):
    return subprocess.run([PY, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


def measured_notes_md() -> str:
    """NOTES_MD from the eval harness, read without importing it."""
    tree = ast.parse((ROOT / "evals" / "map" / "run_seq.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "NOTES_MD" for t in node.targets):
            return node.value.value
    raise AssertionError("NOTES_MD not found in run_seq.py")


def load():
    spec = importlib.util.spec_from_file_location("plain_notes_t", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def tmp():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


def test_text_is_the_measured_text():
    pn = load()
    assert hashlib.sha256(pn.new_file_text().encode("utf-8")).hexdigest() == MEASURED_SHA256
    assert pn.new_file_text() == measured_notes_md()
    assert pn.section_text() == "#" + measured_notes_md()


def test_creates_measured_file(tmp):
    r = run("--root", tmp, "install")
    assert r.returncode == 0, r.stderr
    assert (tmp / "CLAUDE.md").read_bytes() == measured_notes_md().encode("utf-8")
    assert not (tmp / "AGENTS.md").exists()


def test_appends_and_is_idempotent(tmp):
    (tmp / "CLAUDE.md").write_bytes(b"# Project\n\nRun make test.\n")
    assert run("--root", tmp, "install").returncode == 0
    once = (tmp / "CLAUDE.md").read_bytes()
    assert once.startswith(b"# Project\n\nRun make test.\n\n## Notes for this project\n\n")
    assert once.endswith(measured_notes_md().split("\n\n", 1)[1].encode())
    r = run("--root", tmp, "install")
    assert r.returncode == 0 and "already" in r.stdout
    assert (tmp / "CLAUDE.md").read_bytes() == once


@pytest.mark.parametrize("old,sep", [
    (b"x", b"\n\n"), (b"x\n", b"\n"), (b"x\n\n", b""), (b"x\r\ny", b"\r\n\r\n"),
])
def test_blank_line_before_section(tmp, old, sep):
    (tmp / "CLAUDE.md").write_bytes(old)
    assert run("--root", tmp, "install").returncode == 0
    assert (tmp / "CLAUDE.md").read_bytes().startswith(old + sep + b"## Notes")


@pytest.mark.parametrize("old", [b"", BOM, b"\n\n"])
def test_empty_file_gets_measured_text(tmp, old):
    (tmp / "CLAUDE.md").write_bytes(old)
    assert run("--root", tmp, "install").returncode == 0
    bom = BOM if old.startswith(BOM) else b""
    assert (tmp / "CLAUDE.md").read_bytes() == bom + measured_notes_md().encode("utf-8")


def test_keeps_crlf_and_bom(tmp):
    (tmp / "CLAUDE.md").write_bytes(BOM + b"# P\r\n\r\nUse \xc3\xa7ay.\r\n")
    assert run("--root", tmp, "install").returncode == 0
    data = (tmp / "CLAUDE.md").read_bytes()
    assert data.startswith(BOM + b"# P\r\n\r\nUse \xc3\xa7ay.\r\n\r\n## Notes")
    assert b"\n" not in data.replace(b"\r\n", b"")
    assert "already" in run("--root", tmp, "install").stdout


def test_claude_md_even_when_agents_md_exists(tmp):
    (tmp / "AGENTS.md").write_text("# A\n", encoding="utf-8")
    assert run("--root", tmp, "install").returncode == 0
    assert (tmp / "AGENTS.md").read_text(encoding="utf-8") == "# A\n"
    assert (tmp / "CLAUDE.md").read_bytes() == measured_notes_md().encode("utf-8")


def test_file_option_for_other_agents(tmp):
    (tmp / "AGENTS.md").write_text("# A\n", encoding="utf-8")
    assert run("--root", tmp, "--file", "AGENTS.md", "install").returncode == 0
    once = (tmp / "AGENTS.md").read_text(encoding="utf-8")
    assert "## Notes for this project" in once and not (tmp / "CLAUDE.md").exists()
    assert "already" in run("--root", tmp, "--file", "AGENTS.md", "install").stdout
    assert (tmp / "AGENTS.md").read_text(encoding="utf-8") == once
    assert run("--root", tmp, "--file", "../x.md", "install").returncode == 2
    assert run("--root", tmp, "--file", "..", "install").returncode == 2


def test_directory_target_refused(tmp):
    (tmp / "CLAUDE.md").mkdir()
    r = run("--root", tmp, "install")
    assert r.returncode == 2 and "Traceback" not in r.stderr


def test_non_utf8_untouched(tmp):
    (tmp / "CLAUDE.md").write_bytes(b"# caf\xe9\n")
    r = run("--root", tmp, "install")
    assert r.returncode == 2
    assert (tmp / "CLAUDE.md").read_bytes() == b"# caf\xe9\n"


def test_print_and_bad_root(tmp):
    r = run("print")
    assert r.returncode == 0 and r.stdout.startswith("## Notes for this project")
    assert run("--root", tmp / "missing", "install").returncode == 2
