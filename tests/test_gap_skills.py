"""Tests for the gap-targeted skills: portcheck, claimcheck."""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PORT = ROOT / "skills/alfa-portable/scripts/portcheck.py"
CLAIM = ROOT / "skills/alfa-claims/scripts/claimcheck.py"


def run(script, *args, cwd=None):
    return subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", cwd=cwd)


@pytest.fixture
def tmp():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


# ---------- portcheck ----------

BAD_PY = '''import subprocess, sys
from pathlib import Path

def rewrite(p):
    lines = open(p).read().splitlines()
    Path(p).write_text("\\n".join(lines))
    subprocess.run(["python", "x.py"], text=True)
    return Path(p).read_text()
'''

GOOD_PY = '''import subprocess, sys
from pathlib import Path

def rewrite(p):
    data = open(p, "rb").read()
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(data.decode("utf-8"))
    subprocess.run([sys.executable, "x.py"], text=True, encoding="utf-8")
    subprocess.run(["python", "x.py"])  # portcheck: ok  (documented example)
    return Path(p).read_text(encoding="utf-8")
'''


def test_portcheck_flags_each_rule(tmp):
    (tmp / "bad.py").write_text(BAD_PY, encoding="utf-8")
    r = run(PORT, tmp / "bad.py")
    assert r.returncode == 1, r.stdout
    for code in ("P1", "P2", "P3", "P4", "P5"):
        assert f" {code} " in r.stdout, (code, r.stdout)


def test_portcheck_clean_code_and_suppression(tmp):
    (tmp / "good.py").write_text(GOOD_PY, encoding="utf-8")
    r = run(PORT, tmp)
    assert r.returncode == 0, r.stdout
    assert "0 finding(s)" in r.stdout


ALIASED_PY = '''import io, codecs
import subprocess as sp
from subprocess import run, check_output as co
from pathlib import Path

def f(p, m):
    io.open(p)
    codecs.open(p, "r")
    codecs.open(p, "r", "utf-8")
    Path(p).open()
    Path(p).open("rb")
    open(p, m)
    Path(p).write_text("x", "utf-8")
    run(["python", "x.py"], text=True)
    sp.run(["python3", "x"], text=True)
    co(["python"])
'''


def test_portcheck_aliases_and_open_variants(tmp):
    (tmp / "a.py").write_text(ALIASED_PY, encoding="utf-8")
    r = run(PORT, tmp / "a.py")
    got = sorted((int(m.group(1)), m.group(2)) for m in re.finditer(r"a\.py:(\d+): (P\d)", r.stdout))
    assert got == [(7, "P1"), (8, "P1"), (10, "P1"), (12, "P1"), (14, "P3"), (14, "P4"),
                   (15, "P3"), (15, "P4"), (16, "P4")], r.stdout


def test_portcheck_usage_and_bad_input(tmp):
    assert run(PORT).returncode == 2
    assert run(PORT, tmp / "missing.py").returncode == 2
    (tmp / "broken.py").write_bytes(b"def f(:\n")
    (tmp / "nul.py").write_bytes(b"x = 1\0\n")
    (tmp / "latin.py").write_bytes(b"x = 'caf\xe9'\n")
    r = run(PORT, tmp)
    assert r.returncode == 1 and r.stdout.count(" P0 ") == 3 and "Traceback" not in r.stderr


# ---------- claimcheck ----------

def test_claimcheck_flags_unsupported_and_passes_supported(tmp):
    md = tmp / "r.md"
    md.write_text(
        "---\nname: x\ndescription: always\n---\n"
        "The skill saves tokens because the agent reads less.\n\n"
        "The skill saved 17 % of tokens (p = 0.0005, see docs/EVALUATION_NOTES.md).\n\n"
        "This wrapped sentence is long and the claim that it is\n"
        "supported comes on the second line.\n\n"
        "```\nalways in code is ignored\n```\n"
        "| a | b |\n|---|---|\n| only | x |\n",
        encoding="utf-8")
    r = run(CLAIM, md)
    assert r.returncode == 0
    assert "because the agent" in r.stdout and "supported comes" in r.stdout
    assert "17 %" not in r.stdout and "in code" not in r.stdout
    assert ":5:" in r.stdout and ":9:" in r.stdout          # line of the block start
    assert "front" not in r.stdout and "description" not in r.stdout
    assert '"only"' in r.stdout                               # table rows are prose too
    assert run(CLAIM, md, "--strict").returncode == 1


def test_claimcheck_strong_words_need_a_citation(tmp):
    md = tmp / "s.md"
    md.write_text("Plain notes gave the only significant saving (x0.83, p = 0.0005).\n\n"
                  "The status is supported in round 2.\n\n"
                  "The status is supported (see docs/EVALUATION.md).\n\n"
                  "Skills cost about 40 % more tokens.\n", encoding="utf-8")
    out = run(CLAIM, md).stdout
    assert ":1:" in out and ":3:" in out
    assert ":5:" not in out and ":7:" not in out   # cited; scope is not judged (see SKILL.md)


def test_claimcheck_usage(tmp):
    assert run(CLAIM).returncode == 2
    assert run(CLAIM, tmp / "missing.md").returncode == 2
    (tmp / "ok.md").write_text("Plain text with nothing to check.\n", encoding="utf-8")
    assert run(CLAIM, tmp / "ok.md", "--strict").returncode == 0
